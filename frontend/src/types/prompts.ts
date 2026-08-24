export interface AgentPromptMeta {
  agent_key: string
  name: string
  group: string
  description: string
  enabled: boolean
  default_prompt: string
  custom_prompt?: string | null
  is_customized: boolean
  custom_updated_at?: string | null
}

export interface PromptDefaultItem {
  agent_key: string
  name: string
  group: string
  description: string
  enabled: boolean
  current_default: string
  registry_prompt: string
  is_modified: boolean
  updated_at?: string | null
}

export interface PromptDefaultsResponse {
  defaults: PromptDefaultItem[]
}
