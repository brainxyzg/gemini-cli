/**
 * @license
 * Copyright 2025 Google LLC
 * SPDX-License-Identifier: Apache-2.0
 */

import { vi, describe, it, expect, beforeEach, afterEach } from 'vitest';
import * as fsPromises from 'fs/promises';
import * as os from 'os';
import * as path from 'path';
import { loadServerHierarchicalMemory } from './memoryDiscovery.js';
import {
  setGeminiMdFilename,
  DEFAULT_CONTEXT_FILENAME,
} from '../tools/memoryTool.js';
import { FileDiscoveryService } from '../services/fileDiscoveryService.js';
import * as storage from '../core/storage.js';

vi.mock('os');

// Mock the storage module to prevent actual DB writes.
vi.mock('../core/storage.js', () => ({
  clearInstructionalContexts: vi.fn(),
  saveInstructionalContexts: vi.fn(),
  getInstructionalContext: vi.fn(),
}));

describe('loadServerHierarchicalMemory', () => {
  let testRootDir: string;
  let cwd: string;
  let projectRoot: string;
  let homedir: string;

  async function createEmptyDir(fullPath: string) {
    await fsPromises.mkdir(fullPath, { recursive: true });
    return fullPath;
  }

  async function createTestFile(fullPath: string, fileContents: string) {
    await fsPromises.mkdir(path.dirname(fullPath), { recursive: true });
    await fsPromises.writeFile(fullPath, fileContents);
    return path.resolve(testRootDir, fullPath);
  }

  beforeEach(async () => {
    vi.mocked(os.tmpdir).mockReturnValue('/tmp');
    testRootDir = await fsPromises.mkdtemp(
      path.join(os.tmpdir(), 'memory-discovery-test-'),
    );

    vi.resetAllMocks();
    process.env.NODE_ENV = 'test';
    process.env.VITEST = 'true';

    projectRoot = await createEmptyDir(path.join(testRootDir, 'project'));
    cwd = await createEmptyDir(path.join(projectRoot, 'src'));
    homedir = await createEmptyDir(path.join(testRootDir, 'userhome'));
    vi.mocked(os.homedir).mockReturnValue(homedir);
  });

  afterEach(async () => {
    setGeminiMdFilename(DEFAULT_CONTEXT_FILENAME);
    await fsPromises.rm(testRootDir, { recursive: true, force: true });
  });

  it('should return empty memory and count if no context files are found', async () => {
    // When getInstructionalContext is called after finding no files, it should return empty.
    vi.mocked(storage.getInstructionalContext).mockResolvedValue({
      memoryContent: '',
      fileCount: 0,
    });

    const result = await loadServerHierarchicalMemory(
      cwd,
      [],
      false,
      new FileDiscoveryService(projectRoot),
    );

    expect(result).toEqual({
      memoryContent: '',
      fileCount: 0,
    });
    // Ensure we didn't try to save anything.
    expect(storage.saveInstructionalContexts).not.toHaveBeenCalled();
  });

  it('should call save with found content', async () => {
    await createTestFile(
      path.join(homedir, '.gemini', DEFAULT_CONTEXT_FILENAME),
      'global content',
    );

    await loadServerHierarchicalMemory(
      cwd,
      [],
      false,
      new FileDiscoveryService(projectRoot),
    );

    expect(storage.clearInstructionalContexts).toHaveBeenCalledOnce();
    expect(storage.saveInstructionalContexts).toHaveBeenCalledOnce();
    expect(storage.saveInstructionalContexts).toHaveBeenCalledWith(
      expect.arrayContaining([
        expect.objectContaining({ content: 'global content' }),
      ]),
    );
    expect(storage.getInstructionalContext).toHaveBeenCalledOnce();
  });
});
