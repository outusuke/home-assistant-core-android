plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.chaquo.python")
}

android {
    namespace = "dev.hacore.android"
    compileSdk = 35

    defaultConfig {
        applicationId = "dev.hacore.android"
        minSdk = 24
        targetSdk = 34
        versionCode = 1
        versionName = "1.0"
        ndk {
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
    }

    signingConfigs {
        create("release") {
            val keystore = System.getenv("KEYSTORE_PATH")
            if (keystore != null) {
                storeFile = file(keystore)
                storePassword = System.getenv("KEYSTORE_PASSWORD")
                keyAlias = System.getenv("KEY_ALIAS")
                keyPassword = System.getenv("KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            signingConfig = signingConfigs.getByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }
}

chaquopy {
    defaultConfig {
        version = "3.14"
        buildPython("python")
        // pip cannot run from inside the APK, and intents needs a real path to its data
        extractPackages("pip", "home_assistant_intents")
        // Install the CI-built wheel by path so PyPI's homeassistant is never considered
        val haWheel = layout.projectDirectory.dir("wheels").asFile
            .listFiles { f -> f.name.startsWith("homeassistant-") && f.name.endsWith(".whl") }
            ?.firstOrNull() ?: error("homeassistant wheel missing in android/app/wheels")
        pip {
            options("--find-links", layout.projectDirectory.dir("wheels").asFile.path)
            // Flet publishes Android wheels (cryptography, cffi, ...) that PyPI and Chaquopy lack
            options("--extra-index-url", "https://pypi.flet.dev")
            // Exact pins stop pip backtracking into releases without Android wheels
            options("--constraint", rootProject.file("constraints.txt").path)
            install(haWheel.path)
            // Preinstalled so the default integrations work offline
            install("-r", rootProject.file("requirements.txt").path)
        }
    }
}
