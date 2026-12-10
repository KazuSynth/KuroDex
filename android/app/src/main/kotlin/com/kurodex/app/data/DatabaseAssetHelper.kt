package com.kurodex.app.data

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import java.io.File
import java.io.FileOutputStream

object DatabaseAssetHelper {
    private const val ASSET_DB_NAME = "pokedex.db"
    private const val LOCAL_DB_NAME = "kurodex_pokedex.db"
    private const val PREFS_NAME = "kurodex_db_meta"
    private const val KEY_DB_ASSET_VERSION = "asset_version"
    private const val CURRENT_ASSET_VERSION = 2

    @Synchronized
    fun openDatabase(context: Context): SQLiteDatabase {
        val dbFile = context.getDatabasePath(LOCAL_DB_NAME)
        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val installedVersion = prefs.getInt(KEY_DB_ASSET_VERSION, 0)

        val needsCopy = !dbFile.exists() ||
            dbFile.length() < 1024L * 1024L ||
            installedVersion < CURRENT_ASSET_VERSION

        if (needsCopy) {
            val backupFile = if (dbFile.exists() && dbFile.length() >= 1024L * 1024L) {
                File(dbFile.parentFile, "$LOCAL_DB_NAME.bak").also { bak ->
                    runCatching {
                        if (bak.exists()) bak.delete()
                        dbFile.copyTo(bak, overwrite = true)
                    }
                }
            } else null

            copyFromAssetsAtomically(context, dbFile)
            prefs.edit().putInt(KEY_DB_ASSET_VERSION, CURRENT_ASSET_VERSION).apply()

            if (backupFile != null && backupFile.exists()) {
                runCatching {
                    migrateUserTables(backupFile, dbFile)
                }
                backupFile.delete()
            }
        }

        val db = SQLiteDatabase.openDatabase(
            dbFile.absolutePath,
            null,
            SQLiteDatabase.OPEN_READWRITE,
        )
        configurePragmas(db)
        return db
    }

    private fun migrateUserTables(oldDbFile: File, newDbFile: File) {
        val newDb = SQLiteDatabase.openDatabase(
            newDbFile.absolutePath,
            null,
            SQLiteDatabase.OPEN_READWRITE,
        )
        try {
            newDb.execSQL("ATTACH DATABASE ? AS old_db", arrayOf(oldDbFile.absolutePath))
            val oldTables = mutableSetOf<String>()
            newDb.rawQuery(
                "SELECT name FROM old_db.sqlite_master WHERE type = 'table'",
                null,
            ).use { c ->
                while (c.moveToNext()) oldTables.add(c.getString(0))
            }

            newDb.beginTransaction()
            try {
                if ("tracker_profiles" in oldTables) {
                    newDb.execSQL(
                        """
                        CREATE TABLE IF NOT EXISTS tracker_profiles (
                            profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT NOT NULL,
                            base_game_id INTEGER NOT NULL DEFAULT 0,
                            notes TEXT NOT NULL DEFAULT '',
                            updated_at TEXT NOT NULL
                        )
                        """.trimIndent()
                    )
                    newDb.execSQL("DELETE FROM tracker_profiles")
                    newDb.execSQL(
                        """
                        INSERT OR REPLACE INTO tracker_profiles (profile_id, name, base_game_id, notes, updated_at)
                        SELECT profile_id, name, base_game_id, notes, updated_at FROM old_db.tracker_profiles
                        """.trimIndent()
                    )
                }
                if ("profile_tracker" in oldTables) {
                    newDb.execSQL(
                        """
                        CREATE TABLE IF NOT EXISTS profile_tracker (
                            profile_id INTEGER NOT NULL REFERENCES tracker_profiles(profile_id) ON DELETE CASCADE,
                            form_id INTEGER NOT NULL REFERENCES pokemon_forms(id),
                            caught INTEGER NOT NULL DEFAULT 0,
                            shiny_caught INTEGER NOT NULL DEFAULT 0,
                            nickname TEXT NOT NULL DEFAULT '',
                            notes TEXT NOT NULL DEFAULT '',
                            level INTEGER NOT NULL DEFAULT 50,
                            ability_id INTEGER REFERENCES abilities(id),
                            nature_id INTEGER REFERENCES natures(id),
                            item TEXT NOT NULL DEFAULT '',
                            move_ids_json TEXT NOT NULL DEFAULT '[]',
                            updated_at TEXT NOT NULL,
                            PRIMARY KEY (profile_id, form_id)
                        )
                        """.trimIndent()
                    )
                    newDb.execSQL(
                        """
                        INSERT OR REPLACE INTO profile_tracker (
                            profile_id, form_id, caught, shiny_caught, nickname, notes,
                            level, ability_id, nature_id, item, move_ids_json, updated_at
                        )
                        SELECT
                            pt.profile_id, pt.form_id, pt.caught, pt.shiny_caught, pt.nickname, pt.notes,
                            pt.level, pt.ability_id, pt.nature_id, pt.item, pt.move_ids_json, pt.updated_at
                        FROM old_db.profile_tracker pt
                        WHERE pt.form_id IN (SELECT id FROM pokemon_forms)
                        """.trimIndent()
                    )
                }
                if ("user_tracker" in oldTables) {
                    newDb.execSQL(
                        """
                        INSERT OR REPLACE INTO user_tracker (
                            game_id, form_id, caught, shiny_caught, nickname, notes, updated_at
                        )
                        SELECT
                            ut.game_id, ut.form_id, ut.caught, ut.shiny_caught, ut.nickname, ut.notes, ut.updated_at
                        FROM old_db.user_tracker ut
                        WHERE ut.form_id IN (SELECT id FROM pokemon_forms)
                        """.trimIndent()
                    )
                }
                if ("user_teams" in oldTables) {
                    newDb.execSQL(
                        """
                        INSERT OR REPLACE INTO user_teams (team_id, game_id, team_name, slots_json, updated_at)
                        SELECT team_id, game_id, team_name, slots_json, updated_at FROM old_db.user_teams
                        """.trimIndent()
                    )
                }
                newDb.setTransactionSuccessful()
            } finally {
                newDb.endTransaction()
            }
            newDb.execSQL("DETACH DATABASE old_db")
        } finally {
            newDb.close()
        }
    }

    private fun copyFromAssetsAtomically(context: Context, targetFile: File) {
        targetFile.parentFile?.mkdirs()
        val tmpFile = File(targetFile.parentFile, "$LOCAL_DB_NAME.tmp")
        if (tmpFile.exists()) tmpFile.delete()
        File(targetFile.parentFile, "$LOCAL_DB_NAME-wal").delete()
        File(targetFile.parentFile, "$LOCAL_DB_NAME-shm").delete()

        context.assets.open(ASSET_DB_NAME).use { input ->
            FileOutputStream(tmpFile).use { output ->
                val buffer = ByteArray(64 * 1024)
                while (true) {
                    val read = input.read(buffer)
                    if (read <= 0) break
                    output.write(buffer, 0, read)
                }
                output.fd.sync()
            }
        }

        if (targetFile.exists()) targetFile.delete()
        if (!tmpFile.renameTo(targetFile)) {
            tmpFile.copyTo(targetFile, overwrite = true)
            tmpFile.delete()
        }
    }

    private fun configurePragmas(db: SQLiteDatabase) {
        db.enableWriteAheadLogging()
        db.setForeignKeyConstraintsEnabled(true)
        db.rawQuery("PRAGMA synchronous = NORMAL", null).use { it.moveToFirst() }
        db.rawQuery("PRAGMA temp_store = MEMORY", null).use { it.moveToFirst() }
        db.rawQuery("PRAGMA cache_size = -32000", null).use { it.moveToFirst() }
    }
}
