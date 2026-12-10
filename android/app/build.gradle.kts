plugins {
  alias(libs.plugins.android.application)
  alias(libs.plugins.compose.compiler)
}

android {
  namespace = "com.kurodex.app"
  compileSdk = 36

  defaultConfig {
    applicationId = "com.kurodex.app"
    minSdk = 26
    targetSdk = 36
    versionCode = 3
    versionName = "1.1.1"
  }

  signingConfigs {
    create("release") {
      val ksFile = rootProject.file("kurodex-release.jks")
      if (ksFile.exists()) {
        storeFile = ksFile
        storePassword = System.getenv("KURODEX_KS_PASS") ?: "kurodex2026"
        keyAlias = "kurodex"
        keyPassword = System.getenv("KURODEX_KEY_PASS") ?: "kurodex2026"
      }
    }
  }

  buildTypes {
    release {
      isMinifyEnabled = false
      proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
      val relSigning = signingConfigs.findByName("release")
      if (relSigning?.storeFile != null && relSigning.storeFile!!.exists()) {
        signingConfig = relSigning
      } else {
        signingConfig = signingConfigs.getByName("debug")
      }
    }
  }

  compileOptions {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
  }

  buildFeatures {
    compose = true
    aidl = false
    buildConfig = false
    shaders = false
  }

  androidResources {
    noCompress += listOf("webp")
  }

  packaging {
    resources {
      excludes += "/META-INF/{AL2.0,LGPL2.1}"
    }
  }
}

buildscript {
  // Handled by settings.gradle.kts pluginManagement
}

kotlin {
  jvmToolchain(17)
}

dependencies {
  val composeBom = platform(libs.androidx.compose.bom)
  implementation(composeBom)
  androidTestImplementation(composeBom)

  implementation(libs.androidx.core.ktx)
  implementation(libs.androidx.lifecycle.runtime.ktx)
  implementation(libs.androidx.activity.compose)
  implementation(libs.androidx.lifecycle.runtime.compose)
  implementation(libs.androidx.lifecycle.viewmodel.compose)
  implementation(libs.kotlinx.coroutines.android)

  implementation(libs.androidx.compose.ui)
  implementation(libs.androidx.compose.ui.tooling.preview)
  implementation(libs.androidx.compose.material3)
  implementation(libs.androidx.compose.material.icons.extended)

  debugImplementation(libs.androidx.compose.ui.tooling)
  androidTestImplementation(libs.androidx.compose.ui.test.junit4)
  debugImplementation(libs.androidx.compose.ui.test.manifest)

  testImplementation(libs.junit)
  testImplementation(libs.kotlinx.coroutines.test)

  androidTestImplementation(libs.androidx.test.core)
  androidTestImplementation(libs.androidx.test.ext.junit)
  androidTestImplementation(libs.androidx.test.runner)
  androidTestImplementation(libs.androidx.test.espresso.core)
}
