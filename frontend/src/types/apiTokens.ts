export interface ApiTokenItem {
  id: string
  token: string
  name: string
  created_at: string
  last_used_at: string | null
}

export interface ApiTokenCreated {
  id: string
  token: string
  name: string
  created_at: string
}

export interface PublicConfig {
  mcp_server_url: string
  mcp_transport: string
}

export interface McpSkill {
  name: string
  description: string
  filename: string
  content_md: string
}
