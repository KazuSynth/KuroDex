package com.kurodex.app.data

import android.app.ActivityManager
import android.content.Context
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import com.kurodex.app.domain.engine.SpriteCandidatePlanner
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.withContext
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/**
 * Low-RAM-optimized Hybrid 50/50 SpriteLoader:
 * - Memory-byte-aware [LruCache] (12 MB on low-RAM Android devices, up to 24 MB on normal devices)
 * - Uses `inSampleSize = 2` for small thumbnails (4x less RAM, 3x faster decode during fling scrolling!)
 * - Limits concurrent decode threads (`limitedParallelism(3)`) so 4-core low-end CPUs stay smooth
 * - Strictly isolates exact-form & shiny cache keys so base species never hijack alternate forms
 */
class SpriteLoader(context: Context) {
    private val appContext = context.applicationContext

    @OptIn(ExperimentalCoroutinesApi::class)
    private val decodeDispatcher = Dispatchers.IO.limitedParallelism(3)

    private val cache: LruCache<String, ImageBitmap> = run {
        val am = appContext.getSystemService(Context.ACTIVITY_SERVICE) as? ActivityManager
        val isLowRam = am?.isLowRamDevice == true
        val maxKb = if (isLowRam) {
            12 * 1024 // 12 MB cap on Android Go / low-RAM phones
        } else {
            val maxHeapKb = (Runtime.getRuntime().maxMemory() / 1024L).toInt()
            (maxHeapKb / 10).coerceIn(14 * 1024, 24 * 1024)
        }
        object : LruCache<String, ImageBitmap>(maxKb) {
            override fun sizeOf(key: String, value: ImageBitmap): Int {
                return ((value.width * value.height * 4) / 1024).coerceAtLeast(1)
            }
        }
    }

    private val hiddenTempDir: File by lazy {
        File(appContext.cacheDir, ".kurodex_tmp").apply {
            if (!exists()) mkdirs()
            val noMedia = File(this, ".nomedia")
            if (!noMedia.exists()) runCatching { noMedia.createNewFile() }
        }
    }

    private fun sampleFor(targetPx: Int): Int = if (targetPx in 1..144) 2 else 1

    private fun cacheKey(baseKey: String, sampleSize: Int): String =
        if (sampleSize > 1) "$baseKey@s$sampleSize" else baseKey

    fun getCached(
        relativePath: String,
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
        targetPx: Int = 256,
    ): ImageBitmap? {
        val sample = sampleFor(targetPx)
        val exactLocal = SpriteCandidatePlanner.buildExactFormLocalKeys(
            relativePath = relativePath,
            formId = formId,
            speciesId = speciesId,
            shiny = shiny,
        )
        for (key in exactLocal) {
            // Prefer exact sample, or reuse full-res if already decoded in RAM
            cache.get(cacheKey(key, sample))?.let { return it }
            if (sample > 1) cache.get(key)?.let { return it }
        }
        val exactOnline = SpriteCandidatePlanner.buildExactFormOnlineUrls(
            formId = formId,
            speciesId = speciesId,
            shiny = shiny,
        )
        for ((key, _) in exactOnline) {
            cache.get(cacheKey(key, sample))?.let { return it }
            if (sample > 1) cache.get(key)?.let { return it }
        }
        return null
    }

    suspend fun load(
        relativePath: String,
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
        targetPx: Int = 256,
    ): ImageBitmap? {
        getCached(relativePath, formId, speciesId, shiny, targetPx)?.let { return it }
        val sample = sampleFor(targetPx)

        return withContext(decodeDispatcher) {
            val exactLocal = SpriteCandidatePlanner.buildExactFormLocalKeys(
                relativePath = relativePath,
                formId = formId,
                speciesId = speciesId,
                shiny = shiny,
            )

            // 1. Exact-form bundled APK assets
            for (key in exactLocal) {
                decodeBundledAsset(key, sample)?.let { bmp ->
                    cache.put(cacheKey(key, sample), bmp)
                    return@withContext bmp
                }
            }

            // 2. Exact-form 50/50 Online PokéAPI fallback (invisible private cacheDir/.kurodex_tmp)
            val exactOnline = SpriteCandidatePlanner.buildExactFormOnlineUrls(
                formId = formId,
                speciesId = speciesId,
                shiny = shiny,
            )
            for ((key, url) in exactOnline) {
                val ck = cacheKey(key, sample)
                cache.get(ck)?.let { return@withContext it }
                loadOrFetchHiddenTemp(key, url, sample)?.let { bmp ->
                    cache.put(ck, bmp)
                    return@withContext bmp
                }
            }

            // 3. Last-resort fallbacks (exact-form normal if shiny missing, then base species)
            val fallbacks = SpriteCandidatePlanner.buildFallbackLocalKeys(
                formId = formId,
                speciesId = speciesId,
                shiny = shiny,
            )
            for (key in fallbacks) {
                val ck = cacheKey(key, sample)
                cache.get(ck)?.let { return@withContext it }
                decodeBundledAsset(key, sample)?.let { bmp ->
                    cache.put(ck, bmp)
                    return@withContext bmp
                }
            }
            if (shiny) {
                val normalOnline = SpriteCandidatePlanner.buildExactFormOnlineUrls(
                    formId = formId,
                    speciesId = speciesId,
                    shiny = false,
                )
                for ((key, url) in normalOnline) {
                    val ck = cacheKey(key, sample)
                    cache.get(ck)?.let { return@withContext it }
                    loadOrFetchHiddenTemp(key, url, sample)?.let { bmp ->
                        cache.put(ck, bmp)
                        return@withContext bmp
                    }
                }
            }
            null
        }
    }

    private fun decodeBundledAsset(key: String, sampleSize: Int): ImageBitmap? {
        val assetPath = "sprites/$key"
        val opts = BitmapFactory.Options().apply { inSampleSize = sampleSize }
        return runCatching {
            appContext.assets.open(assetPath).use { stream ->
                BitmapFactory.decodeStream(stream, null, opts)?.asImageBitmap()
            }
        }.getOrNull()
    }

    private fun loadOrFetchHiddenTemp(cacheKey: String, urlStr: String, sampleSize: Int): ImageBitmap? {
        val safeName = cacheKey.replace('/', '_')
        val tmpFile = File(hiddenTempDir, safeName)
        val opts = BitmapFactory.Options().apply { inSampleSize = sampleSize }

        if (tmpFile.exists() && tmpFile.length() > 64L) {
            val existing = runCatching {
                BitmapFactory.decodeFile(tmpFile.absolutePath, opts)?.asImageBitmap()
            }.getOrNull()
            if (existing != null) return existing
            tmpFile.delete()
        }

        val bytes = fetchBytes(urlStr) ?: return null
        val decoded = runCatching {
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, opts)?.asImageBitmap()
        }.getOrNull() ?: return null

        runCatching {
            tmpFile.writeBytes(bytes)
        }
        return decoded
    }

    private fun fetchBytes(urlStr: String): ByteArray? = runCatching {
        val conn = (URL(urlStr).openConnection() as HttpURLConnection).apply {
            connectTimeout = 5_000
            readTimeout = 6_000
            instanceFollowRedirects = true
            setRequestProperty("User-Agent", "KuroDex-Android/1.2")
        }
        try {
            if (conn.responseCode != HttpURLConnection.HTTP_OK) return null
            conn.inputStream.use { it.readBytes() }
        } finally {
            conn.disconnect()
        }
    }.getOrNull()
}
