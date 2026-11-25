import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Release signing comes from a properties file outside the repository.
val signingProps = Properties().apply {
    val f = file(System.getenv("LEANAPP_SIGNING") ?: "../signing.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

android {
    namespace = "app.leanoffline"
    compileSdk = 36

    defaultConfig {
        applicationId = "app.leanoffline"
        minSdk = 29
        targetSdk = 36
        versionCode = (System.getenv("LEANAPP_VERSION_CODE") ?: "1").toInt()
        versionName = System.getenv("LEANAPP_VERSION_NAME") ?: "0.1.0"
        ndk { abiFilters += listOf("arm64-v8a") }
        // remote debugging of the WebView (useful while testing pre-release builds)
        buildConfigField("boolean", "WEBVIEW_DEBUG", System.getenv("LEANAPP_WEBVIEW_DEBUG") ?: "false")
    }

    // Generated inputs (engine binaries, web client, content bundles) are produced by
    // scripts/build-apk.sh outside the source tree.
    val gen = System.getenv("LEANAPP_GEN_DIR")
    if (gen != null) {
        sourceSets["main"].assets.srcDir("$gen/assets")
        sourceSets["main"].jniLibs.srcDir("$gen/jniLibs")
    }

    signingConfigs {
        if (signingProps.isNotEmpty()) {
            create("release") {
                storeFile = file(signingProps.getProperty("storeFile"))
                storePassword = signingProps.getProperty("storePassword")
                keyAlias = signingProps.getProperty("keyAlias")
                keyPassword = signingProps.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("release")
        }
    }

    packaging {
        // The Lean engine is an executable shipped as liblean.so; it must be
        // extracted to nativeLibraryDir, the only place an app may exec from.
        jniLibs.useLegacyPackaging = true
    }

    androidResources {
        // bundles are already zstd-compressed
        noCompress += listOf("zst")
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    buildFeatures { buildConfig = true }
}

kotlin {
    compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17) }
}

dependencies {
    implementation("androidx.webkit:webkit:1.14.0")
    implementation("com.github.luben:zstd-jni:1.5.7-29@aar")
}
