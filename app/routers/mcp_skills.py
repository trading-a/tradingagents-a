"""MCP 配套 Skill 内容端点（供前端展示/复制）"""
from pathlib import Path

from fastapi import APIRouter, Depends

from app.routers.auth_db import get_current_user

router = APIRouter(prefix="/api/system", tags=["mcp-skills"])

SKILLS_DIR = Path(__file__).resolve().parent.parent / "mcp_server" / "skills"

# 固定顺序：分析 → 报告
SKILL_ORDER = [
    ("tradingagents-analysis", "使用 MCP 提交并跟进股票多智能体分析（analyze_stock → get_analysis_status → get_analysis_result）"),
    ("tradingagents-reports", "查询用户分析历史与按日期获取完整报告（list_analysis_history / list_reports_by_date / get_analysis_result）"),
]


@router.get("/mcp-skills")
async def get_mcp_skills(user: dict = Depends(get_current_user)):
    skills = []
    for filename, description in SKILL_ORDER:
        content = (SKILLS_DIR / f"{filename}.md").read_text(encoding="utf-8")
        skills.append({
            "name": filename,
            "description": description,
            "filename": f"{filename}.md",
            "content_md": content,
        })
    return {"success": True, "data": {"skills": skills}, "message": ""}
