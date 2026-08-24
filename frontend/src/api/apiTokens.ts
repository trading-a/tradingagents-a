import { ApiClient } from './request'
import type { ApiTokenCreated, ApiTokenItem, McpSkill, PublicConfig } from '@/types/apiTokens'

export const apiTokensApi = {
  createToken: (name: string) =>
    ApiClient.post<ApiTokenCreated>('/api/user/api-tokens', { name }),

  listTokens: () =>
    ApiClient.get<{ tokens: ApiTokenItem[] }>('/api/user/api-tokens'),

  revokeToken: (id: string) =>
    ApiClient.delete<{ ok: boolean }>(`/api/user/api-tokens/${id}`),

  getPublicConfig: () =>
    ApiClient.get<PublicConfig>('/api/system/public-config'),

  getMcpSkills: () => ApiClient.get<{ skills: McpSkill[] }>('/api/system/mcp-skills'),
}
