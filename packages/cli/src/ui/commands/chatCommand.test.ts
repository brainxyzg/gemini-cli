/**
 * @license
 * Copyright 2025 Google LLC
 * SPDX-License-Identifier: Apache-2.0
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { chatCommand } from './chatCommand.js';
import { createMockCommandContext } from '../../test-utils/mockCommandContext.js';
import {
  getAllSessions,
  getHistoryBySession,
  deleteSession,
  SessionInfo,
} from '@google/gemini-cli-core';
import { HistoryItemWithoutId, MessageType } from '../types.js';
import { Content } from '@google/genai';

vi.mock('@google/gemini-cli-core', async (importOriginal) => {
  const original =
    await importOriginal<typeof import('@google/gemini-cli-core')>();
  return {
    ...original,
    getAllSessions: vi.fn(),
    getHistoryBySession: vi.fn(),
    deleteSession: vi.fn(),
  };
});

describe('chatCommand', () => {
  let mockContext: ReturnType<typeof createMockCommandContext>;

  beforeEach(() => {
    vi.clearAllMocks();
    mockContext = createMockCommandContext();
  });

  it('should have the correct main command definition', () => {
    expect(chatCommand.name).toBe('chat');
    expect(chatCommand.description).toBe('Manage conversation history.');
    expect(chatCommand.subCommands).toHaveLength(4);
  });

  describe('list subcommand', () => {
    const listCommand = chatCommand.subCommands?.find((c) => c.name === 'list');

    it('should inform when no sessions are found', async () => {
      vi.mocked(getAllSessions).mockResolvedValue([]);
      const result = await listCommand?.action?.(mockContext, '');
      expect(result).toEqual({
        type: 'message',
        messageType: 'info',
        content: 'No saved conversation sessions found.',
      });
    });

    it('should list found sessions', async () => {
      const sessions: SessionInfo[] = [
        {
          sessionId: 'session-1-xxxxxxxx',
          startTime: new Date('2023-01-01T12:00:00Z').toISOString(),
          lastMessageTime: new Date('2023-01-01T12:30:00Z').toISOString(),
          messageCount: 10,
        },
      ];
      vi.mocked(getAllSessions).mockResolvedValue(sessions);
      const result = await listCommand?.action?.(mockContext, '');
      const content = (result as { content: string }).content;
      expect(content).toContain('List of saved conversations:');
      expect(content).toContain('session-');
      expect(content).toContain('10 messages');
    });
  });

  describe('save subcommand', () => {
    const saveCommand = chatCommand.subCommands?.find((c) => c.name === 'save');
    it('should inform the user that saving is automatic', async () => {
      const result = await saveCommand?.action?.(mockContext, 'anything');
      expect(result).toEqual({
        type: 'message',
        messageType: 'info',
        content:
          'Conversation history is now saved automatically with every message.',
      });
    });
  });

  describe('resume subcommand', () => {
    const resumeCommand = chatCommand.subCommands?.find(
      (c) => c.name === 'resume',
    );

    it('should return an error if session_id is missing', async () => {
      const result = await resumeCommand?.action?.(mockContext, '  ');
      expect(result).toEqual({
        type: 'message',
        messageType: 'error',
        content: 'Missing session_id. Usage: /chat resume <session_id>',
      });
    });

    it('should inform if session is not found', async () => {
      const sessionId = 'non-existent-id';
      vi.mocked(getHistoryBySession).mockResolvedValue([]);
      const result = await resumeCommand?.action?.(mockContext, sessionId);
      expect(result).toEqual({
        type: 'message',
        messageType: 'info',
        content: `No saved session found with id: ${sessionId}.`,
      });
    });

    it('should resume a conversation', async () => {
      const sessionId = 'session-1';
      const conversation: Content[] = [
        { role: 'user', parts: [{ text: 'Hello' }] },
        { role: 'model', parts: [{ text: 'Hi there!' }] },
      ];
      const expectedUiHistory: HistoryItemWithoutId[] = [
        { type: MessageType.USER, text: 'Hello' },
        { type: MessageType.GEMINI, text: 'Hi there!' },
      ];

      vi.mocked(getHistoryBySession).mockResolvedValue(conversation);
      const result = await resumeCommand?.action?.(mockContext, sessionId);

      expect(getHistoryBySession).toHaveBeenCalledWith(sessionId);
      expect(result).toEqual({
        type: 'load_history',
        history: expectedUiHistory,
        clientHistory: conversation,
        sessionId,
      });
    });

    describe('completion', () => {
      it('should provide completion suggestions', async () => {
        const sessions: SessionInfo[] = [
          {
            sessionId: 'alpha-session',
            messageCount: 1,
            startTime: '',
            lastMessageTime: '',
          },
          {
            sessionId: 'beta-session',
            messageCount: 1,
            startTime: '',
            lastMessageTime: '',
          },
        ];
        vi.mocked(getAllSessions).mockResolvedValue(sessions);

        const result = await resumeCommand?.completion?.(mockContext, 'a');
        expect(result).toEqual(['alpha-session']);
      });
    });
  });

  describe('delete subcommand', () => {
    const deleteCommand = chatCommand.subCommands?.find(
      (c) => c.name === 'delete',
    );
    const tag = 'my-session-id';

    it('should return an error if session_id is missing', async () => {
      const result = await deleteCommand?.action?.(mockContext, '  ');
      expect(result).toEqual({
        type: 'message',
        messageType: 'error',
        content: 'Missing session_id. Usage: /chat delete <session_id>',
      });
    });

    it('should ask for confirmation', async () => {
      const result = await deleteCommand?.action?.(mockContext, tag);
      expect(result?.type).toBe('confirm_action');
    });

    it('should delete the conversation if confirmed', async () => {
      const contextWithConfirmation = {
        ...mockContext,
        overwriteConfirmed: true,
      };
      await deleteCommand?.action?.(contextWithConfirmation, tag);
      expect(deleteSession).toHaveBeenCalledWith(tag);
    });

    describe('completion', () => {
      it('should provide completion suggestions', async () => {
        const sessions: SessionInfo[] = [
          {
            sessionId: 'alpha-session',
            messageCount: 1,
            startTime: '',
            lastMessageTime: '',
          },
          {
            sessionId: 'beta-session',
            messageCount: 1,
            startTime: '',
            lastMessageTime: '',
          },
        ];
        vi.mocked(getAllSessions).mockResolvedValue(sessions);
        const result = await deleteCommand?.completion?.(mockContext, 'b');
        expect(result).toEqual(['beta-session']);
      });
    });
  });
});
