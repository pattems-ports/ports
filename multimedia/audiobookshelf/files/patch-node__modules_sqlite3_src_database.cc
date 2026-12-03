Drop once audiobookshelf ships https://github.com/advplyr/audiobookshelf/pull/5648

--- node_modules/sqlite3/src/database.cc.orig	2026-10-11 04:12:45 UTC
+++ node_modules/sqlite3/src/database.cc
@@ -173,6 +173,10 @@ void Database::Work_Open(napi_env e, void* data) {
     else {
         // Set default database handle values.
         sqlite3_busy_timeout(db->_handle, 1000);
+        // databases/sqlite3 is built with SQLITE_DQS=0, but audiobookshelf
+        // still has double-quoted string literals in a few raw queries
+        sqlite3_db_config(db->_handle, SQLITE_DBCONFIG_DQS_DML, 1, (int*)0);
+        sqlite3_db_config(db->_handle, SQLITE_DBCONFIG_DQS_DDL, 1, (int*)0);
     }
 }
 
