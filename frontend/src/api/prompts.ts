import { ApiClient } from './request'
import type { AgentPromptMeta, PromptDefaultsResponse } from '@/types/prompts'

export const promptsApi = {
  getUserPromptsMeta: () =>
    ApiClient.get<AgentPromptMeta[]>('/api/user-prompts/meta'),

  saveUserPrompt: (agentKey: string, prompt: string) =>
    ApiClient.put<{ ok: boolean; message: string }>(`/api/user-prompts/${agentKey}`, { prompt }),

  resetUserPrompt: (agentKey: string) =>
    ApiClient.delete<{ ok: boolean; message: string }>(`/api/user-prompts/${agentKey}`),

  getPromptDefaults: () =>
    ApiClient.get<PromptDefaultsResponse>('/api/prompt-defaults'),

  savePromptDefault: (agentKey: string, prompt: string) =>
    ApiClient.put<{ ok: boolean; message: string }>(`/api/prompt-defaults/${agentKey}`, { prompt }),

  resetPromptDefault: (agentKey: string) =>
    ApiClient.post<{ ok: boolean; message: string }>(`/api/prompt-defaults/${agentKey}/reset`),
}
