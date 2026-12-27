// The iPhone app: one web view with the pages (web/package.py --bundles), and Lean (ios/engine)
// on threads of the app. The pages and Lean exchange messages; see ios/pages/native-worker.mjs.
#import <UIKit/UIKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#import <WebKit/WebKit.h>
#include <os/proc.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <string>
#include <vector>
#include "lean-offline.h"

static NSString *const kScheme = @"leanoffline";
static NSString *const kStart = @"leanoffline://app/index.html";
static NSString *const kLastPage = @"LastPage";

// === folders and the log ===

static NSURL *supportFolder() {
    NSURL *url = [NSFileManager.defaultManager URLForDirectory:NSApplicationSupportDirectory inDomain:NSUserDomainMask
                                             appropriateForURL:nil create:YES error:nil];
    return url;
}
// the copy of the pages' storage, which iCloud or the computer back up with the app
static NSURL *storageCopy() { return [supportFolder() URLByAppendingPathComponent:@"storage-copy.json"]; }

// The log is a file that the Files app shows ("On My iPhone"), as an app that was not built in
// Xcode has no other place to report a problem. Lean's own error output goes there too.
static void openLog() {
    NSURL *documents = [NSFileManager.defaultManager URLForDirectory:NSDocumentDirectory inDomain:NSUserDomainMask
                                                   appropriateForURL:nil create:YES error:nil];
    NSURL *log = [documents URLByAppendingPathComponent:@"log.txt"];
    NSURL *previous = [documents URLByAppendingPathComponent:@"log-previous.txt"];
    [NSFileManager.defaultManager removeItemAtURL:previous error:nil];
    [NSFileManager.defaultManager moveItemAtURL:log toURL:previous error:nil];
    freopen(log.fileSystemRepresentation, "a", stderr);
    setvbuf(stderr, nullptr, _IOLBF, 0);
}
static void writeLog(const char *line) {
    time_t now = time(nullptr);
    struct tm parts;
    localtime_r(&now, &parts);
    char stamp[32];
    strftime(stamp, sizeof(stamp), "%H:%M:%S", &parts);
    size_t length = strlen(line);
    fprintf(stderr, "%s %s%s", stamp, line, length && line[length - 1] == '\n' ? "" : "\n");
}

// === the pages' files ===

// The self-test in the simulator (ios/tests/simulator.sh): a script for the pages, as
// ios/tests/shell.py --script runs it on Linux
static NSString *selfTest() {
    static const char *path = getenv("LEAN_OFFLINE_SELFTEST");
    return path ? @(path) : nil;
}
static NSMutableArray *gSaved = [NSMutableArray new], *gCopied = [NSMutableArray new];

// All pages are in one file, whose index has the lines "OFFSET SIZE PATH" (ios/package.py)
@interface LOFiles : NSObject <WKURLSchemeHandler>
@end

@implementation LOFiles {
    NSData *_data;
    NSMutableDictionary<NSString *, NSValue *> *_ranges;
}
- (instancetype)init {
    self = [super init];
    NSURL *folder = NSBundle.mainBundle.resourceURL;
    _data = [NSData dataWithContentsOfURL:[folder URLByAppendingPathComponent:@"pages.bin"] options:NSDataReadingMappedAlways error:nil];
    _ranges = [NSMutableDictionary dictionary];
    NSString *index = [NSString stringWithContentsOfURL:[folder URLByAppendingPathComponent:@"pages.idx"] encoding:NSUTF8StringEncoding error:nil];
    for (NSString *line in [index componentsSeparatedByString:@"\n"]) {
        NSRange first = [line rangeOfString:@" "];
        if (first.location == NSNotFound) continue;
        NSRange second = [line rangeOfString:@" " options:0 range:NSMakeRange(first.location + 1, line.length - first.location - 1)];
        if (second.location == NSNotFound) continue;
        NSRange range = NSMakeRange(static_cast<NSUInteger>(line.longLongValue),
                                    static_cast<NSUInteger>([line substringFromIndex:first.location + 1].longLongValue));
        if (NSMaxRange(range) <= _data.length)
            _ranges[[@"/" stringByAppendingString:[line substringFromIndex:second.location + 1]]] = [NSValue valueWithRange:range];
    }
    writeLog([NSString stringWithFormat:@"%lu pages", static_cast<unsigned long>(_ranges.count)].UTF8String);
    return self;
}
- (NSData *)fileAtPath:(NSString *)path {
    NSValue *range = _ranges[path];
    return range ? [_data subdataWithRange:range.rangeValue] : nil;
}
- (void)webView:(WKWebView *)webView startURLSchemeTask:(id<WKURLSchemeTask>)task {
    NSURL *url = task.request.URL;
    NSString *path = url.path.length ? url.path : @"/";
    NSData *data = [self fileAtPath:path];
    if (!data) {  // a folder; NSURL.path has no slash at its end
        path = [path stringByAppendingPathComponent:@"index.html"];
        data = [self fileAtPath:path];
    }
    static NSDictionary<NSString *, NSString *> *types = @{
        @"html": @"text/html; charset=utf-8", @"js": @"text/javascript; charset=utf-8", @"mjs": @"text/javascript; charset=utf-8",
        @"css": @"text/css; charset=utf-8", @"json": @"application/json", @"txt": @"text/plain; charset=utf-8",
        @"lean": @"text/plain; charset=utf-8", @"md": @"text/plain; charset=utf-8", @"svg": @"image/svg+xml", @"png": @"image/png",
        @"jpg": @"image/jpeg", @"jpeg": @"image/jpeg", @"webp": @"image/webp", @"gif": @"image/gif", @"ico": @"image/x-icon",
        @"ttf": @"font/ttf", @"otf": @"font/otf", @"woff": @"font/woff", @"woff2": @"font/woff2",
    };
    NSString *type = data ? types[path.pathExtension.lowercaseString] ?: @"application/octet-stream" : @"text/plain; charset=utf-8";
    NSHTTPURLResponse *response = [[NSHTTPURLResponse alloc] initWithURL:url statusCode:data ? 200 : 404 HTTPVersion:@"HTTP/1.1" headerFields:@{
        @"Content-Type": type, @"Content-Length": @(data.length).stringValue, @"Cache-Control": @"no-cache" }];
    [task didReceiveResponse:response];
    [task didReceiveData:data ?: [NSData data]];
    [task didFinish];
}
- (void)webView:(WKWebView *)webView stopURLSchemeTask:(id<WKURLSchemeTask>)task {}
@end

// === the view ===

@interface LOViewController : UIViewController <WKScriptMessageHandler, WKNavigationDelegate, WKUIDelegate>
@property(nonatomic) WKWebView *webView;
@property(nonatomic) int worker;  // the last one that a page started
- (void)sendEvent:(NSDictionary *)event;
- (void)keepPage;
- (void)forgetPage;
@end

static __weak LOViewController *gController;

// Fills an empty storage from its copy (ios/pages/page.mjs), or nil without one
static NSString *restoreScript() {
    NSString *copy = [NSString stringWithContentsOfURL:storageCopy() encoding:NSUTF8StringEncoding error:nil];
    if (!copy.length) return nil;
    return [NSString stringWithFormat:@"if (!localStorage.length) for (const [key, value] of Object.entries(%@)) localStorage.setItem(key, value)", copy];
}

// Events of the engine, from its threads, which have no autorelease pool of their own. The main
// queue keeps the events' order.
static void sendEvent(NSDictionary *event) {
    dispatch_async(dispatch_get_main_queue(), ^{ [gController sendEvent:event]; });
}
static void engineReady(void *, int worker) {
    @autoreleasepool { sendEvent(@{ @"type": @"ready", @"worker": @(worker) }); }
}
static void engineMessage(void *, int worker, const char *json, size_t size) {
    @autoreleasepool {
        NSString *text = [[NSString alloc] initWithBytes:json length:size encoding:NSUTF8StringEncoding];
        if (text) sendEvent(@{ @"type": @"message", @"worker": @(worker), @"text": text });
    }
}
static void engineEnded(void *, int worker, const char *error) {
    if (error) writeLog((std::string("worker ended: ") + error).c_str());
    @autoreleasepool {
        NSString *text = error ? [NSString stringWithUTF8String:error] : nil;
        sendEvent(@{ @"type": @"ended", @"worker": @(worker), @"error": text ?: @"" });
    }
}
static void engineProgress(void *, int worker, uint64_t done, uint64_t total) {
    @autoreleasepool { sendEvent(@{ @"type": @"install", @"worker": @(worker), @"done": @(done), @"total": @(total) }); }
}
static void engineLog(void *, const char *line) {
    writeLog(line);
    @autoreleasepool {
        if (NSString *text = [NSString stringWithUTF8String:line]) sendEvent(@{ @"type": @"log", @"text": text });
    }
}

static void startEngine() {
    NSURL *data = [supportFolder() URLByAppendingPathComponent:@"lean" isDirectory:YES];
    [NSFileManager.defaultManager createDirectoryAtURL:data withIntermediateDirectories:YES attributes:nil error:nil];
    // it can be unpacked again
    [data setResourceValue:@YES forKey:NSURLIsExcludedFromBackupKey error:nil];
    setenv("TMPDIR", NSTemporaryDirectory().fileSystemRepresentation, 1);
    NSString *bundles = [NSBundle.mainBundle.resourcePath stringByAppendingPathComponent:@"bundles"];
    lo_callbacks callbacks = { nullptr, engineReady, engineMessage, engineEnded, engineProgress, engineLog };
    if (const char *problem = lo_init(bundles.fileSystemRepresentation, data.path.fileSystemRepresentation, callbacks))
        writeLog(problem);
}

// NSArray of NSString as a list for the engine, valid as long as this object
struct StringList {
    std::vector<std::string> strings;
    std::vector<const char *> pointers;
    explicit StringList(id value) {
        if ([value isKindOfClass:NSArray.class])
            for (id item in (NSArray *)value)
                if ([item isKindOfClass:NSString.class]) strings.push_back(((NSString *)item).UTF8String);
        for (std::string const &s : strings) pointers.push_back(s.c_str());
        pointers.push_back(nullptr);
    }
};

@implementation LOViewController

- (void)viewDidLoad {
    [super viewDidLoad];
    gController = self;
    self.view.backgroundColor = UIColor.systemBackgroundColor;
    WKWebViewConfiguration *configuration = [WKWebViewConfiguration new];
    [configuration setURLSchemeHandler:[LOFiles new] forURLScheme:kScheme];
    [configuration.userContentController addScriptMessageHandler:self name:@"leanOffline"];
    if (NSString *restore = restoreScript())
        [configuration.userContentController addUserScript:[[WKUserScript alloc] initWithSource:restore
            injectionTime:WKUserScriptInjectionTimeAtDocumentStart forMainFrameOnly:YES]];
    WKWebView *webView = self.webView = [[WKWebView alloc] initWithFrame:CGRectZero configuration:configuration];
    webView.navigationDelegate = self;
    webView.UIDelegate = self;
    webView.allowsBackForwardNavigationGestures = YES;
    webView.scrollView.contentInsetAdjustmentBehavior = UIScrollViewContentInsetAdjustmentNever;
    webView.scrollView.bounces = NO;
    webView.inspectable = YES;  // Safari on a Mac can show the pages' console
    webView.translatesAutoresizingMaskIntoConstraints = NO;
    [self.view addSubview:webView];
    // The page has the space that the keyboard leaves, as in Android's version
    UILayoutGuide *safe = self.view.safeAreaLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
        [webView.topAnchor constraintEqualToAnchor:safe.topAnchor],
        [webView.leadingAnchor constraintEqualToAnchor:safe.leadingAnchor],
        [webView.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor],
        [webView.bottomAnchor constraintEqualToAnchor:self.view.keyboardLayoutGuide.topAnchor],
    ]];
    // the page that was open when iOS ended the app in the background
    NSString *last = [NSUserDefaults.standardUserDefaults stringForKey:kLastPage];
    [NSUserDefaults.standardUserDefaults removeObjectForKey:kLastPage];
    NSURL *start = last && !selfTest() ? [NSURL URLWithString:last] : nil;
    if (![start.scheme isEqualToString:kScheme]) start = [NSURL URLWithString:kStart];
    [webView loadRequest:[NSURLRequest requestWithURL:start]];
}

- (void)keepPage {
    [NSUserDefaults.standardUserDefaults setObject:self.webView.URL.absoluteString forKey:kLastPage];
}
- (void)forgetPage {
    [NSUserDefaults.standardUserDefaults removeObjectForKey:kLastPage];
}

- (void)sendEvent:(NSDictionary *)event {
    [self.webView callAsyncJavaScript:@"globalThis.leanOfflineEvent?.(event)" arguments:@{ @"event": event }
                              inFrame:nil inContentWorld:WKContentWorld.pageWorld completionHandler:nil];
}

// === messages of the pages ===

- (void)userContentController:(WKUserContentController *)controller didReceiveScriptMessage:(WKScriptMessage *)message {
    if (![message.body isKindOfClass:NSDictionary.class] || ![message.frameInfo.securityOrigin.protocol isEqualToString:kScheme]) return;
    NSDictionary *body = message.body;
    NSString *type = body[@"type"];
    int worker = [body[@"worker"] isKindOfClass:NSNumber.class] ? [body[@"worker"] intValue] : 0;
    NSString *text = [body[@"text"] isKindOfClass:NSString.class] ? body[@"text"] : @"";
    if ([type isEqual:@"start"]) {
        StringList bundles(body[@"bundles"]), all(body[@"allBundles"]), leanPath(body[@"leanPath"]), options(body[@"options"]);
        NSString *directory = [body[@"directory"] isKindOfClass:NSString.class] ? body[@"directory"] : @"";
        self.worker = worker;
        lo_keep_only(all.pointers.data());
        lo_start(worker, bundles.pointers.data(), leanPath.pointers.data(), options.pointers.data(), directory.UTF8String);
    } else if ([type isEqual:@"send"]) {
        NSData *data = [text dataUsingEncoding:NSUTF8StringEncoding];
        if (data) lo_send(worker, static_cast<const char *>(data.bytes), data.length);
    } else if ([type isEqual:@"stop"]) {
        lo_stop(worker);
    } else if ([type isEqual:@"copy"]) {
        if (selfTest()) [gCopied addObject:text];
        else UIPasteboard.generalPasteboard.string = text;
    } else if ([type isEqual:@"save"]) {
        NSString *name = [body[@"name"] isKindOfClass:NSString.class] ? body[@"name"] : @"lean-offline.txt";
        if (selfTest()) [gSaved addObject:@{ @"name": name, @"text": text }];
        else [self saveText:text name:name];
    } else if ([type isEqual:@"keep-storage"]) {
        [[text dataUsingEncoding:NSUTF8StringEncoding] writeToURL:storageCopy() options:NSDataWritingAtomic error:nil];
    } else if ([type isEqual:@"log"]) {
        writeLog(text.UTF8String);
    } else if ([type isEqual:@"screenshot"] && selfTest()) {
        writeLog([NSString stringWithFormat:@"SCREENSHOT %@", body[@"name"]].UTF8String);
    }
}

/// Lets the player choose where to save the file
- (void)saveText:(NSString *)text name:(NSString *)name {
    NSURL *folder = [[NSURL fileURLWithPath:NSTemporaryDirectory()] URLByAppendingPathComponent:NSUUID.UUID.UUIDString];
    [NSFileManager.defaultManager createDirectoryAtURL:folder withIntermediateDirectories:YES attributes:nil error:nil];
    NSURL *file = [folder URLByAppendingPathComponent:[name stringByReplacingOccurrencesOfString:@"/" withString:@"-"]];
    NSError *error;
    if (![text writeToURL:file atomically:YES encoding:NSUTF8StringEncoding error:&error]) {
        writeLog(error.localizedDescription.UTF8String);
        return;
    }
    UIDocumentPickerViewController *picker = [[UIDocumentPickerViewController alloc] initForExportingURLs:@[ file ] asCopy:YES];
    [self presentViewController:picker animated:YES completion:nil];
}

// === navigation: the app's pages here, everything else in the browser ===

- (void)webView:(WKWebView *)webView decidePolicyForNavigationAction:(WKNavigationAction *)action
    decisionHandler:(void (^)(WKNavigationActionPolicy))decisionHandler {
    NSURL *url = action.request.URL;
    if ([url.scheme isEqualToString:kScheme] || [url.scheme isEqualToString:@"about"] || [url.scheme isEqualToString:@"blob"]) {
        decisionHandler(WKNavigationActionPolicyAllow);
        return;
    }
    decisionHandler(WKNavigationActionPolicyCancel);
    if (action.navigationType == WKNavigationTypeLinkActivated) [UIApplication.sharedApplication openURL:url options:@{} completionHandler:nil];
}
- (WKWebView *)webView:(WKWebView *)webView createWebViewWithConfiguration:(WKWebViewConfiguration *)configuration
    forNavigationAction:(WKNavigationAction *)action windowFeatures:(WKWindowFeatures *)features {
    // links that ask for a new window
    NSURL *url = action.request.URL;
    if ([url.scheme isEqualToString:kScheme]) [webView loadRequest:action.request];
    else if (url) [UIApplication.sharedApplication openURL:url options:@{} completionHandler:nil];
    return nil;
}
- (void)webView:(WKWebView *)webView didFinishNavigation:(WKNavigation *)navigation {
    [webView.configuration.userContentController removeAllUserScripts];  // restoreScript
    if (!selfTest()) return;
    static NSDictionary *state = @{};
    static int runs = 0;
    int run = ++runs;
    NSString *script = [NSString stringWithContentsOfFile:selfTest() encoding:NSUTF8StringEncoding error:nil];
    NSString *page = webView.URL.path;
    writeLog([@"self-test on " stringByAppendingString:page].UTF8String);
    [webView callAsyncJavaScript:script ?: @"throw new Error('no script')" arguments:@{ @"state": state, @"saved": gSaved, @"copied": gCopied }
                         inFrame:nil inContentWorld:WKContentWorld.pageWorld completionHandler:^(id answer, NSError *error) {
        if (error) {
            // also when the page goes away: then the next one goes on
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 10 * NSEC_PER_SEC), dispatch_get_main_queue(), ^{
                if (run == runs)
                    writeLog([NSString stringWithFormat:@"SELF-TEST FAILED: %@", error.userInfo[@"WKJavaScriptExceptionMessage"] ?: error].UTF8String);
            });
            return;
        }
        if (![answer isKindOfClass:NSDictionary.class]) return;
        state = answer[@"state"] ?: state;
        if ([answer[@"result"] isKindOfClass:NSString.class]) writeLog([@"SELF-TEST PASSED: " stringByAppendingString:answer[@"result"]].UTF8String);
    }];
}
- (void)webViewWebContentProcessDidTerminate:(WKWebView *)webView {
    writeLog("the pages' process ended: loading the page again");
    lo_stop(self.worker);  // the page could not do it
    [webView reload];
}

// === the pages' alert, confirm and prompt ===

- (void)showPanel:(NSString *)text input:(NSString *)input cancel:(BOOL)cancel done:(void (^)(BOOL, NSString *))done {
    UIAlertController *alert = [UIAlertController alertControllerWithTitle:nil message:text preferredStyle:UIAlertControllerStyleAlert];
    if (input) [alert addTextFieldWithConfigurationHandler:^(UITextField *field) { field.text = input; }];
    // the system's own words, in its language
    NSBundle *words = [NSBundle bundleForClass:UIApplication.class];
    if (cancel) [alert addAction:[UIAlertAction actionWithTitle:[words localizedStringForKey:@"Cancel" value:@"Cancel" table:nil]
                                                          style:UIAlertActionStyleCancel handler:^(UIAlertAction *) { done(NO, nil); }]];
    __weak UIAlertController *weakAlert = alert;
    [alert addAction:[UIAlertAction actionWithTitle:[words localizedStringForKey:@"OK" value:@"OK" table:nil]
                                              style:UIAlertActionStyleDefault handler:^(UIAlertAction *) { done(YES, weakAlert.textFields.firstObject.text); }]];
    if (self.presentedViewController) { done(NO, nil); return; }
    [self presentViewController:alert animated:YES completion:nil];
}
- (void)webView:(WKWebView *)webView runJavaScriptAlertPanelWithMessage:(NSString *)message initiatedByFrame:(WKFrameInfo *)frame completionHandler:(void (^)(void))done {
    [self showPanel:message input:nil cancel:NO done:^(BOOL, NSString *) { done(); }];
}
- (void)webView:(WKWebView *)webView runJavaScriptConfirmPanelWithMessage:(NSString *)message initiatedByFrame:(WKFrameInfo *)frame completionHandler:(void (^)(BOOL))done {
    [self showPanel:message input:nil cancel:YES done:^(BOOL ok, NSString *) { done(ok); }];
}
- (void)webView:(WKWebView *)webView runJavaScriptTextInputPanelWithPrompt:(NSString *)prompt defaultText:(NSString *)text initiatedByFrame:(WKFrameInfo *)frame
    completionHandler:(void (^)(NSString *))done {
    [self showPanel:prompt input:text ?: @"" cancel:YES done:^(BOOL ok, NSString *answer) { done(ok ? answer : nil); }];
}
@end

// === the app ===

@interface LOSceneDelegate : UIResponder <UIWindowSceneDelegate>
@property(nonatomic) UIWindow *window;
@end
@implementation LOSceneDelegate
- (void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session options:(UISceneConnectionOptions *)options {
    self.window = [[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scene];
    self.window.rootViewController = [LOViewController new];
    [self.window makeKeyAndVisible];
}
- (void)sceneDidEnterBackground:(UIScene *)scene { [gController keepPage]; }
- (void)sceneWillEnterForeground:(UIScene *)scene { [gController forgetPage]; }
@end

@interface LOAppDelegate : UIResponder <UIApplicationDelegate>
@end
@implementation LOAppDelegate
- (BOOL)application:(UIApplication *)application didFinishLaunchingWithOptions:(NSDictionary *)options {
    openLog();
    UIDevice *device = UIDevice.currentDevice;
    writeLog([NSString stringWithFormat:@"Lean Offline %@, %@ %@, %llu MB of memory, %zu MB available to the app",
        NSBundle.mainBundle.infoDictionary[@"CFBundleShortVersionString"], device.systemName, device.systemVersion,
        NSProcessInfo.processInfo.physicalMemory >> 20, os_proc_available_memory() >> 20].UTF8String);
    startEngine();
    return YES;
}
- (UISceneConfiguration *)application:(UIApplication *)application configurationForConnectingSceneSession:(UISceneSession *)session
                              options:(UISceneConnectionOptions *)options {
    UISceneConfiguration *configuration = [[UISceneConfiguration alloc] initWithName:@"Main" sessionRole:session.role];
    configuration.delegateClass = LOSceneDelegate.class;
    return configuration;
}
- (void)applicationDidReceiveMemoryWarning:(UIApplication *)application {
    writeLog([NSString stringWithFormat:@"memory warning: %zu MB available to the app", os_proc_available_memory() >> 20].UTF8String);
}
@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(LOAppDelegate.class));
    }
}
