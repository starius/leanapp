// The libraries' files, unpacked from the app's bundles into large images that are mapped at
// addresses of their own.
//
// Lean maps each .olean file at the address that it was written for, which is anywhere in 47 bits.
// An iOS process has only a few gigabytes of addresses, so stock Lean would read every file into
// memory and correct its pointers there: more memory than iOS gives an app. Here the pointers are
// corrected once, in the file, for an address where this device has room. The mapped images are
// clean file pages, which iOS can drop and does not count as the app's memory. There is one image
// per bundle, as iOS also limits how many files are in use.
#pragma once
#include <atomic>
#include <cstdint>
#include <functional>
#include <stdexcept>
#include <string>
#include <vector>

namespace lo {

struct error : std::runtime_error { using std::runtime_error::runtime_error; };
struct cancelled {};

struct image_file { std::string path; uint64_t offset; uint64_t size; };
struct image {
    std::string key;                // the bundle's name and digest
    uint64_t base = 0, size = 0;    // the address its pointers are for; 0: none, unpack it again
    std::vector<image_file> files;  // paths relative to the content folder
    bool mapped = false;
};

// Reads which images exist; `data` is the app's folder for them, `bundles` has the packed ones.
void images_init(std::string const & bundles, std::string const & data);
std::string const & content_root();

// Unpacks the missing ones of `bundles` ("FILE SHA256") and maps all. Throws `cancelled` once
// `cancel` is set. `progress` gets the unpacked bytes of this call.
void install_bundles(std::vector<std::string> const & bundles, std::atomic<bool> const & cancel,
                     std::function<void(uint64_t)> const & progress);
// Whether every one of `bundles` is unpacked already
bool bundles_installed(std::vector<std::string> const & bundles);
// Deletes the unpacked bundles that are not in `keep` (those of an earlier version of the app)
void remove_other_bundles(std::vector<std::string> const & keep);

// unpack.cpp: unpacks the xz-compressed tar file `bundle`: Lean's files (their pointers still
// filtered, content/olean_filter.py) one after another into the file `image_path`, others to
// `root`. Returns the files in the image.
std::vector<image_file> unpack_bundle(std::string const & bundle, std::string const & image_path,
                                      std::string const & root, std::atomic<bool> const & cancel,
                                      std::function<void(uint64_t)> const & progress);

// olean.cpp: corrects all pointers of the image at `data` so that it can be mapped at `base`.
// `filtered`: the pointers of .olean files are still as in the bundle.
void rebase_image(char * data, std::vector<image_file> const & files, uint64_t base, bool filtered);

}
