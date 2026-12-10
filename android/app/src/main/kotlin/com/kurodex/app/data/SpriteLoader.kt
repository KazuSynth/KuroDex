package com.kurodex.app.data

import android.content.Context
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import com.kurodex.app.domain.engine.SpriteCandidatePlanner
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/**
 * Hybrid 50/50 SpriteLoader:
 * 1. Bundled local WebP assets in APK (`assets/sprites/...`)
 * 2. Invisible private temporary cache (`context.cacheDir/.kurodex_tmp` with `.nomedia`)
 *    populated on demand from PokéAPI Sprites when a form/shiny sprite is missing locally.
 *    NEVER writes to visible external storage or gallery folders.
 *
 * Strict isolation:
 * - [getCached] ONLY checks RAM cache for THIS EXACT FORM + THIS EXACT SHINY MODE.
 *   A cached base-species sprite (e.g. Vulpix #37) can NEVER hijack an alternate form
 *   (e.g. Vulpix Alola #10103), and a cached normal sprite can NEVER hijack a shiny sprite.
 * - [load] resolves strictly:
 *   (1) Exact-form local bundled assets ->
 *   (2) Exact-form invisible temp / PokéAPI HTTPS ->
 *   (3) Exact-form normal fallback (if shiny missing everywhere) ->
 *   (4) Base-species fallback (absolute last resort only).
 */
class SpriteLoader(context: Context) {
    private val appContext = context.applicationContext
    private val cache = LruCache<String, ImageBitmap>(280)

    private val hiddenTempDir: File by lazy {
        File(appContext.cacheDir, ".kurodex_tmp").apply {
            if (!exists()) mkdirs()
            val noMedia = File(this, ".nomedia")
            if (!noMedia.exists()) runCatching { noMedia.createNewFile() }
        }
    }

    fun getCached(
        relativePath: String,
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
    ): ImageBitmap? {
        val exactLocal = SpriteCandidatePlanner.buildExactFormLocalKeys(
            relativePath = relativePath,
            formId = formId,
            speciesId = speciesId,
            shiny = shiny,
        )
        for (key in exactLocal) {
            cache.get(key)?.let { return it }
        }
        val exactOnline = SpriteCandidatePlanner.buildExactFormOnlineUrls(
            formId = formId,
            speciesId = speciesId,
            shiny = shiny,
        )
        for ((cacheKey, _) in exactOnline) {
            cache.get(cacheKey)?.let { return it }
        }
        return null
    }

    suspend fun load(
        relativePath: String,
        formId: Int? = null,
        speciesId: Int? = null,
        shiny: Boolean = false,
    ): ImageBitmap? {
        // 1. Strict exact-form RAM cache check (never hits base species or wrong shiny mode!)
        getCached(relativePath, formId, speciesId, shiny)?.let { return it }

        return withContext(Dispatchers.IO) {
            val exactLocal = SpriteCandidatePlanner.buildExactFormLocalKeys(
                relativePath = relativePath,
                formId = formId,
                speciesId = speciesId,
                shiny = shiny,
            )

            // 2. Exact-form bundled APK assets
            for (key in exactLocal) {
                decodeBundledAsset(key)?.let { bmp ->
                    cache.put(key, bmp)
                    return@withContext bmp
                }
            }

            // 3. Exact-form 50/50 Online PokéAPI fallback (invisible private cacheDir/.kurodex_tmp)
            val exactOnline = SpriteCandidatePlanner.buildExactFormOnlineUrls(
                formId = formId,
                speciesId = speciesId,
                shiny = shiny,
            )
            for ((cacheKey, url) in exactOnline) {
                cache.get(cacheKey)?.let { return@withContext it }
                loadOrFetchHiddenTemp(cacheKey, url)?.let { bmp ->
                    cache.put(cacheKey, bmp)
                    return@withContext bmp
                }
            }

            // 4. Last-resort fallbacks (exact-form normal if shiny missing, then base species)
            val fallbacks = SpriteCandidatePlanner.buildFallbackLocalKeys(
                formId = formId,
                speciesId = speciesId,
                shiny = shiny,
            )
            for (key in fallbacks) {
                cache.get(key)?.let { return@withContext it }
                decodeBundledAsset(key)?.let { bmp ->
                    cache.put(key, bmp)
                    return@withContext bmp
                }
            }
            if (shiny) {
                val normalOnline = SpriteCandidatePlanner.buildExactFormOnlineUrls(
                    formId = formId,
                    speciesId = speciesId,
                    shiny = false,
                )
                for ((cacheKey, url) in normalOnline) {
                    cache.get(cacheKey)?.let { return@withContext it }
                    loadOrFetchHiddenTemp(cacheKey, url)?.let { bmp ->
                        cache.put(cacheKey, bmp)
                        return@withContext bmp
                    }
                }
            }
            null
        }
    }

    private fun decodeBundledAsset(key: String): ImageBitmap? {
        val assetPath = "sprites/$key"
        return runCatching {
            appContext.assets.open(assetPath).use { stream ->
                BitmapFactory.decodeStream(stream)?.asImageBitmap()
            }
        }.getOrNull()
    }

    private fun loadOrFetchHiddenTemp(cacheKey: String, urlStr: String): ImageBitmap? {
        val safeName = cacheKey.replace('/', '_')
        val tmpFile = File(hiddenTempDir, safeName)

        if (tmpFile.exists() && tmpFile.length() > 64L) {
            val existing = runCatching {
                BitmapFactory.decodeFile(tmpFile.absolutePath)?.asImageBitmap()
            }.getOrNull()
            if (existing != null) return existing
            tmpFile.delete()
        }

        val bytes = fetchBytes(urlStr) ?: return null
        val decoded = runCatching {
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size)?.asImageBitmap()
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
            setRequestProperty("User-Agent", "KuroDex-Android/1.1.1")
        }
        try {
            if (conn.responseCode != HttpURLConnection.HTTP_OK) return null
            conn.inputStream.use { it.readBytes() }
        } finally {
            conn.disconnect()
        }
    }.getOrNull()
}
