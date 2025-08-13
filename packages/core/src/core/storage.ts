/**
 * @license
 * Copyright 2025 Google LLC
 * SPDX-License-Identifier: Apache-2.0
 */

import { open, Database } from 'sqlite';
import sqlite3 from 'sqlite3';
import * as path from 'path';
import * as fs from 'fs/promises';
import { homedir } from 'os';
import { randomUUID } from 'crypto';
import { Content } from '@google/genai';
import { getProjectTempDir } from '../utils/paths.js';
import { GEMINI_CONFIG_DIR } from '../tools/memoryTool.js';

// Define the path for the database
function getDbPath(): string {
  // GEMINI_CONFIG_DIR can be undefined in some tests, so default to .gemini
  return path.join(homedir(), GEMINI_CONFIG_DIR || '.gemini', 'gemini.db');
}

let db: Database<sqlite3.Database, sqlite3.Statement> | null = null;

export async function getDb(): Promise<
  Database<sqlite3.Database, sqlite3.Statement>
> {
  if (!db) {
    await initDatabase();
  }
  return db!;
}

async function migrateCheckpointsToDb(
  db: Database<sqlite3.Database, sqlite3.Statement>,
): Promise<void> {
  const tempDir = getProjectTempDir(process.cwd());
  if (!tempDir) return;

  try {
    const files = await fs.readdir(tempDir);
    const checkpointFiles = files.filter(
      (f) => f.startsWith('checkpoint-') && f.endsWith('.json'),
    );

    if (checkpointFiles.length === 0) return;

    for (const file of checkpointFiles) {
      const filePath = path.join(tempDir, file);
      try {
        const fileContent = await fs.readFile(filePath, 'utf-8');
        const conversation = JSON.parse(fileContent) as Content[];

        if (Array.isArray(conversation) && conversation.length > 0) {
          const newSessionId = randomUUID();
          for (const message of conversation) {
            if (
              message.role &&
              (message.role === 'user' || message.role === 'model') &&
              message.parts
            ) {
              await db.run(
                'INSERT INTO conversation_history (session_id, role, content) VALUES (?, ?, ?)',
                [newSessionId, message.role, JSON.stringify(message.parts)],
              );
            }
          }
        }

        // Rename file to prevent re-migration
        await fs.rename(filePath, `${filePath}.migrated`);
      } catch {
        // ignore errors
      }
    }
  } catch {
    // This can happen if the temp directory doesn't exist, which is fine.
  }
}

export async function initDatabase(): Promise<void> {
  try {
    const dbPath = getDbPath();
    // Ensure the directory exists before trying to open the database.
    await fs.mkdir(path.dirname(dbPath), { recursive: true });

    db = await open({
      filename: dbPath,
      driver: sqlite3.Database,
    });

    await db.exec(`
      CREATE TABLE IF NOT EXISTS instructional_context (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        path TEXT NOT NULL UNIQUE,
        content TEXT NOT NULL,
        loaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
      );
    `);

    await db.exec(`
      CREATE TABLE IF NOT EXISTS conversation_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('user', 'model')),
        content TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
      );
    `);

    await db.exec(`
      CREATE TABLE IF NOT EXISTS migration_status (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        migration_name TEXT NOT NULL UNIQUE,
        completed_at DATETIME DEFAULT CURRENT_TIMESTAMP
      );
    `);

    // Run migrations if they haven't been run yet.
    const migration = await db.get(
      'SELECT * FROM migration_status WHERE migration_name = ?',
      ['v1_checkpoints'],
    );

    if (!migration) {
      await migrateCheckpointsToDb(db);
      await db.run('INSERT INTO migration_status (migration_name) VALUES (?)', [
        'v1_checkpoints',
      ]);
    }
  } catch (error) {
    console.error('Error initializing database:', error);
    throw error;
  }
}

export async function clearInstructionalContexts(): Promise<void> {
  const db = await getDb();
  await db.run('DELETE FROM instructional_context');
}

export async function saveInstructionalContexts(
  contexts: {
    path: string;
    content: string;
  }[],
): Promise<void> {
  const db = await getDb();
  // Using a transaction for bulk inserts is much more efficient.
  await db.run('BEGIN TRANSACTION');
  try {
    const stmt = await db.prepare(
      'INSERT OR REPLACE INTO instructional_context (path, content) VALUES (?, ?)',
    );
    for (const context of contexts) {
      await stmt.run(context.path, context.content);
    }
    await stmt.finalize();
    await db.run('COMMIT');
  } catch (e) {
    await db.run('ROLLBACK');
    throw e;
  }
}

export async function getInstructionalContext(
  currentWorkingDirectoryForDisplay: string,
): Promise<{
  memoryContent: string;
  fileCount: number;
}> {
  const db = await getDb();
  const rows = await db.all(
    'SELECT path, content FROM instructional_context ORDER BY id',
  );

  if (!rows) {
    return { memoryContent: '', fileCount: 0 };
  }

  const memoryContent = rows
    .map((row) => {
      const displayPath = path.isAbsolute(row.path)
        ? path.relative(currentWorkingDirectoryForDisplay, row.path)
        : row.path;
      return `--- Context from: ${displayPath} ---\n${row.content.trim()}\n--- End of Context from: ${displayPath} ---`;
    })
    .join('\n\n');

  return { memoryContent, fileCount: rows.length };
}

export async function saveMessage(
  sessionId: string,
  role: 'user' | 'model',
  content: object,
): Promise<void> {
  const db = await getDb();
  await db.run(
    'INSERT INTO conversation_history (session_id, role, content) VALUES (?, ?, ?)',
    [sessionId, role, JSON.stringify(content)],
  );
}

export async function getHistoryBySession(
  sessionId: string,
): Promise<unknown[]> {
  const db = await getDb();
  const rows = await db.all(
    'SELECT role, content FROM conversation_history WHERE session_id = ? ORDER BY timestamp ASC',
    [sessionId],
  );
  return rows.map((row) => ({
    role: row.role,
    parts: JSON.parse(row.content),
  }));
}

export interface SessionInfo {
  sessionId: string;
  startTime: string;
  lastMessageTime: string;
  messageCount: number;
}

export async function getAllSessions(): Promise<Array<SessionInfo>> {
  const db = await getDb();
  const rows = await db.all(`
    SELECT
      session_id as sessionId,
      MIN(timestamp) as startTime,
      MAX(timestamp) as lastMessageTime,
      COUNT(id) as messageCount
    FROM conversation_history
    GROUP BY session_id
    ORDER BY lastMessageTime DESC
  `);
  return rows as Array<SessionInfo>;
}

export async function deleteSession(sessionId: string): Promise<void> {
  const db = await getDb();
  await db.run('DELETE FROM conversation_history WHERE session_id = ?', [
    sessionId,
  ]);
}
