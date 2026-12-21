plugins {
    alias(libs.plugins.android.application)
}

android {
    namespace = "cl.inacap.nuam"
    compileSdk {
        version = release(37)
    }

    defaultConfig {
        applicationId = "cl.inacap.nuam"
        minSdk = 24
        targetSdk = 37
        versionCode = 1
        // Prototipo en desarrollo (NUAM-66): solo consulta, datos de prueba.
        versionName = "0.1.0-prototipo"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    buildTypes {
        debug {
            // Emulador de Android Studio: 10.0.2.2 es el PC donde corre Django (runserver).
            // Solo esta versión permite HTTP, y solo hacia 10.0.2.2 (src/debug/res/xml).
            buildConfigField("String", "API_BASE_URL", "\"http://10.0.2.2:8000/api/v1/\"")
        }
        release {
            // Solo HTTPS. El servidor de pruebas para el teléfono está pendiente: se entrega
            // con -PNUAM_API_URL=https://.../api/v1/ y nunca apunta a la EC2 de la entrega.
            val url = (project.findProperty("NUAM_API_URL") as String?) ?: "https://servidor-pendiente.invalid/api/v1/"
            require(url.startsWith("https://")) { "La versión release solo admite HTTPS" }
            buildConfigField("String", "API_BASE_URL", "\"$url\"")
            optimization {
                enable = true
                packageScope = setOf("androidx.**", "kotlin.**", "kotlinx.**")
            }
        }
    }
    buildFeatures {
        viewBinding = true
        buildConfig = true
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.appcompat)
    implementation(libs.material)
    implementation(libs.androidx.activity.ktx)
    implementation(libs.androidx.constraintlayout)
    implementation(libs.androidx.recyclerview)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(libs.androidx.datastore.preferences)
    implementation(libs.retrofit)
    implementation(libs.retrofit.converter.gson)
    testImplementation(libs.junit)
}
