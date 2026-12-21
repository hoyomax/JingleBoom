plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.compose.compiler)
}

// Standard `./gradlew assembleRelease` produces an unsigned Release APK for
// cloud/platform signing. `Build.ps1` sets `-PxmasLocalInstall=true` to use a
// separate output tree and the local debug key for headset testing.
val localInstall = providers.gradleProperty("xmasLocalInstall").orNull.toBoolean()
val noelPreview = localInstall && providers.gradleProperty("noelPreview").orNull.toBoolean()
val customBuildDir = providers.gradleProperty("xmasBuildDir").orNull
if (!customBuildDir.isNullOrBlank()) {
    layout.buildDirectory.set(file(customBuildDir))
} else if (localInstall) {
    layout.buildDirectory.set(layout.projectDirectory.dir("build-local"))
}

android {
    namespace = "com.hoyomax.xmasspace"
    compileSdk = 35

    androidResources {
        // Keep GPU textures (ASTC/KTX), streaming BGM, and pre-compressed GLBs uncompressed for zero-copy mmap loading!
        noCompress += listOf("ktx", "ogg", "glb", "wav")
        // Retain the retired flipbooks and standalone snow textures in source.
        // The playable assets use Volume04 geometry and the embedded props/snow maps.
        ignoreAssetsPatterns.addAll(listOf("opening", "blessings", "snowball_basecolor.png",
            "snowball_normal.png", "snowball_roughness.png"))
    }

    defaultConfig {
        applicationId = if (noelPreview) "com.hoyomax.xmasspace.noelc" else "com.hoyomax.xmasspace"
        manifestPlaceholders["appLabel"] = if (noelPreview) "@string/noel_preview_name" else "@string/app_name"
        manifestPlaceholders["voiceScheme"] = if (noelPreview) "xmasspacenoelc" else "xmasspace"
        minSdk = 35
        targetSdk = 35
        versionCode = 110
        versionName = "V1.0.8"

        // Stage defaults:
        // "1" = StageStyle.Mixed (100% virtual + 100% real passthrough)
        // "2" = StageStyle.Progressive (crown dial between real room and full VR)
        // "3" = StageStyle.Full (100% virtual)
        val stageStyle = providers.gradleProperty("xmasStageStyle").orElse("1").get().toInt()
        val roomLevel = providers.gradleProperty("xmasRoomLevel").orElse("80").get().toInt()
        manifestPlaceholders["stageId"] = "XmasSpaceStage"
        manifestPlaceholders["stageStyle"] = stageStyle.toString()
        manifestPlaceholders["stageImmersion"] = roomLevel.toString()
        manifestPlaceholders["stageImmersionMin"] = roomLevel.toString()
        manifestPlaceholders["stageImmersionMax"] = "100"
        buildConfigField("boolean", "HAND_PREVIEW", noelPreview.toString())
        buildConfigField("int", "STAGE_STYLE", stageStyle.toString())
        buildConfigField("int", "ROOM_LEVEL", roomLevel.toString())

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        ndk { abiFilters.add("arm64-v8a") }
    }

    // Both builds use the same offline masters. Keep the original WAVs in main
    // so the source art can be re-exported without accumulating compression.
    sourceSets.getByName("release").res.srcDir("src/audible/res")
    sourceSets.getByName("debug").res.srcDir("src/audible/res")

    buildTypes {
        release {
            if (localInstall) signingConfig = signingConfigs.getByName("debug")
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    kotlinOptions {
        jvmTarget = "11"
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    testOptions {
        unitTests.all {
            it.jvmArgs("-Dfile.encoding=UTF-8")
        }
    }
}

dependencies {
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation(libs.androidx.core.ktx)
    implementation(platform(libs.spatial.bom))
    implementation(libs.spatial.core)
    implementation(libs.spatial.ui.platform)
    implementation(libs.spatial.ui.foundation)
    implementation(libs.spatial.ui.design)
    implementation(libs.spatial.ui.sense)
    implementation(libs.spatial.ui.tracking)
    implementation(libs.spatial.ml.securemr)
    implementation(libs.spatial.ml.readback)
    implementation(libs.androidx.ui.tooling)
    implementation(libs.androidx.annotation)
    implementation(libs.androidx.appcompat)
    implementation("com.google.mlkit:face-detection:16.1.7")
    implementation(files("libs/onnxruntime-android-1.22.0.aar"))
    testImplementation(libs.junit)
    androidTestImplementation(libs.androidx.junit)
    androidTestImplementation(libs.androidx.espresso.core)
    debugImplementation(libs.androidx.ui.tooling.preview)
}

configurations.all {
    resolutionStrategy {
        exclude("androidx.compose.ui", "ui")
        exclude("androidx.compose.ui", "ui-graphics")
        exclude("androidx.compose.ui", "ui-text")
        exclude("androidx.compose.foundation", "foundation")
    }
}
