/**
 * @license
 * Copyright 2025 Google LLC
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';
import { Text } from 'ink';
import {
  getAllSessions,
  getHistoryBySession,
  deleteSession,
  SessionInfo,
  Content,
} from '@google/gemini-cli-core';
import { Colors } from '../colors.js';
import {
  SlashCommand,
  MessageActionReturn,
  CommandKind,
  SlashCommandActionReturn,
} from './types.js';
import { HistoryItemWithoutId, MessageType } from '../types.js';

const getSessions = async (): Promise<SessionInfo[]> => {
  try {
    return await getAllSessions();
  } catch {
    // This might happen if the db hasn't been created yet.
    return [];
  }
};

const listCommand: SlashCommand = {
  name: 'list',
  description: 'List saved conversation sessions',
  kind: CommandKind.BUILT_IN,
  action: async (): Promise<MessageActionReturn> => {
    const sessions = await getSessions();
    if (sessions.length === 0) {
      return {
        type: 'message',
        messageType: 'info',
        content: 'No saved conversation sessions found.',
      };
    }

    const maxIdLength = Math.max(
      ...sessions.map((s) => s.sessionId.slice(0, 8).length),
    );

    let message = 'List of saved conversations:\n\n';
    for (const session of sessions) {
      const paddedId = session.sessionId.slice(0, 8).padEnd(maxIdLength, ' ');
      const startTime = new Date(session.startTime).toLocaleString();
      const messageCount = `${session.messageCount} messages`.padEnd(12, ' ');
      message += `  - \u001b[36m${paddedId}\u001b[0m  \u001b[90m(${messageCount} | started ${startTime})\u001b[0m\n`;
    }
    message += `\n\u001b[90mUse '/chat resume <session_id>' to load a conversation.\u001b[0m`;
    return {
      type: 'message',
      messageType: 'info',
      content: message,
    };
  },
};

const saveCommand: SlashCommand = {
  name: 'save',
  description: 'Informs user that conversation history is saved automatically.',
  kind: CommandKind.BUILT_IN,
  action: async (): Promise<SlashCommandActionReturn | void> => ({
    type: 'message',
    messageType: 'info',
    content:
      'Conversation history is now saved automatically with every message.',
  }),
};

const resumeCommand: SlashCommand = {
  name: 'resume',
  altNames: ['load'],
  description:
    'Resume a conversation from a session. Usage: /chat resume <session_id>',
  kind: CommandKind.BUILT_IN,
  action: async (context, args): Promise<SlashCommandActionReturn | void> => {
    const sessionId = args.trim();
    if (!sessionId) {
      return {
        type: 'message',
        messageType: 'error',
        content: 'Missing session_id. Usage: /chat resume <session_id>',
      };
    }

    const conversation = await getHistoryBySession(sessionId);

    if (conversation.length === 0) {
      return {
        type: 'message',
        messageType: 'info',
        content: `No saved session found with id: ${sessionId}.`,
      };
    }

    const rolemap: { [key: string]: MessageType } = {
      user: MessageType.USER,
      model: MessageType.GEMINI,
    };

    const uiHistory: HistoryItemWithoutId[] = conversation.map((item) => {
      const text =
        (item as { parts: Array<{ text?: string }> }).parts
          ?.filter((m) => !!m.text)
          .map((m) => m.text)
          .join('') || '';
      return {
        type:
          ((item as { role: string }).role &&
            rolemap[(item as { role: string }).role]) ||
          MessageType.GEMINI,
        text,
      } as HistoryItemWithoutId;
    });

    return {
      type: 'load_history',
      history: uiHistory,
      clientHistory: conversation as Content[],
      sessionId,
    };
  },
  completion: async (_context, partialArg) =>
    (await getSessions())
      .map((s) => s.sessionId)
      .filter((id) => id.startsWith(partialArg)),
};

const deleteCommand: SlashCommand = {
  name: 'delete',
  description:
    'Delete a conversation session. Usage: /chat delete <session_id>',
  kind: CommandKind.BUILT_IN,
  action: async (context, args): Promise<SlashCommandActionReturn | void> => {
    const sessionId = args.trim();
    if (!sessionId) {
      return {
        type: 'message',
        messageType: 'error',
        content: 'Missing session_id. Usage: /chat delete <session_id>',
      };
    }

    // A simple confirmation before deleting.
    if (!context.overwriteConfirmed) {
      return {
        type: 'confirm_action',
        prompt: React.createElement(
          Text,
          null,
          'Are you sure you want to delete session ',
          React.createElement(
            Text,
            { color: Colors.AccentPurple },
            sessionId.slice(0, 8),
          ),
          '?',
        ),
        originalInvocation: {
          raw: context.invocation?.raw || `/chat delete ${sessionId}`,
        },
      };
    }

    await deleteSession(sessionId);

    return {
      type: 'message',
      messageType: 'info',
      content: `Conversation session '${sessionId.slice(0, 8)}' has been deleted.`,
    };
  },
  completion: async (_context, partialArg) =>
    (await getSessions())
      .map((s) => s.sessionId)
      .filter((id) => id.startsWith(partialArg)),
};

export const chatCommand: SlashCommand = {
  name: 'chat',
  description: 'Manage conversation history.',
  kind: CommandKind.BUILT_IN,
  subCommands: [listCommand, saveCommand, resumeCommand, deleteCommand],
};
