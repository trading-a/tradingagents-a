"""用户活动日志数据模型"""
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ===== 行为类型枚举 =====

class ActivityType:
    """用户行为类型常量"""
    # 账户
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    REGISTER = "REGISTER"
    PASSWORD_CHANGE = "PASSWORD_CHANGE"
    PROFILE_UPDATE = "PROFILE_UPDATE"
    # 分析
    SINGLE_ANALYSIS = "SINGLE_ANALYSIS"
    BATCH_ANALYSIS = "BATCH_ANALYSIS"
    ANALYSIS_CANCEL = "ANALYSIS_CANCEL"
    # 筛选
    SCREENING = "SCREENING"
    # 自选
    FAVORITE_ADD = "FAVORITE_ADD"
    FAVORITE_DELETE = "FAVORITE_DELETE"
    # 模拟交易
    PAPER_BUY = "PAPER_BUY"
    PAPER_SELL = "PAPER_SELL"
    PAPER_ORDER_CANCEL = "PAPER_ORDER_CANCEL"
    # 报告
    REPORT_VIEW = "REPORT_VIEW"
    # 消费
    BALANCE_RECHARGE = "BALANCE_RECHARGE"
    BALANCE_CONSUME = "BALANCE_CONSUME"
    # 浏览
    STOCK_SEARCH = "STOCK_SEARCH"
    EXPORT_DATA = "EXPORT_DATA"
    PAGE_VIEW = "PAGE_VIEW"

    # 所有类型列表
    ALL_TYPES = [
        LOGIN, LOGOUT, REGISTER, PASSWORD_CHANGE, PROFILE_UPDATE,
        SINGLE_ANALYSIS, BATCH_ANALYSIS, ANALYSIS_CANCEL,
        SCREENING, FAVORITE_ADD, FAVORITE_DELETE,
        PAPER_BUY, PAPER_SELL, PAPER_ORDER_CANCEL,
        REPORT_VIEW, BALANCE_RECHARGE, BALANCE_CONSUME,
        STOCK_SEARCH, EXPORT_DATA, PAGE_VIEW,
    ]


ACTIVITY_TYPE_NAMES = {
    ActivityType.LOGIN: "用户登录",
    ActivityType.LOGOUT: "退出登录",
    ActivityType.REGISTER: "用户注册",
    ActivityType.PASSWORD_CHANGE: "修改密码",
    ActivityType.PROFILE_UPDATE: "更新个人资料",
    ActivityType.SINGLE_ANALYSIS: "单股分析",
    ActivityType.BATCH_ANALYSIS: "批量分析",
    ActivityType.ANALYSIS_CANCEL: "取消分析",
    ActivityType.SCREENING: "股票筛选",
    ActivityType.FAVORITE_ADD: "添加自选股",
    ActivityType.FAVORITE_DELETE: "删除自选股",
    ActivityType.PAPER_BUY: "模拟买入",
    ActivityType.PAPER_SELL: "模拟卖出",
    ActivityType.PAPER_ORDER_CANCEL: "撤销模拟订单",
    ActivityType.REPORT_VIEW: "查看分析报告",
    ActivityType.BALANCE_RECHARGE: "余额充值",
    ActivityType.BALANCE_CONSUME: "余额消费",
    ActivityType.STOCK_SEARCH: "股票搜索",
    ActivityType.EXPORT_DATA: "导出数据",
    ActivityType.PAGE_VIEW: "页面访问",
}


# ===== 数据模型 =====

class IPRegion(BaseModel):
    country: str = ""
    province: str = ""
    city: str = ""
    isp: str = ""


class UserActivityLog(BaseModel):
    """用户活动日志完整模型"""
    user_id: str
    username: str
    activity_type: str
    action: str
    details: Dict[str, Any] = Field(default_factory=dict)
    ip_address: str = "unknown"
    ip_region: IPRegion = Field(default_factory=IPRegion)
    user_agent: str = ""
    session_id: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserActivityResponse(BaseModel):
    """用户端响应（简化视图）"""
    id: str = ""
    activity_type: str
    activity_type_name: str = ""
    action: str
    ip_address: str = ""
    ip_region_str: str = ""  # 格式化的归属地字符串，如 "广东省深圳市"
    created_at: str = ""


class UserActivityAdminResponse(BaseModel):
    """管理端响应（完整视图）"""
    id: str = ""
    user_id: str
    username: str
    activity_type: str
    activity_type_name: str = ""
    action: str
    details: Dict[str, Any] = Field(default_factory=dict)
    ip_address: str = ""
    ip_region: IPRegion = Field(default_factory=IPRegion)
    user_agent: str = ""
    session_id: str = ""
    created_at: str = ""


class ActivityQuery(BaseModel):
    """活动日志查询参数"""
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    user_id: Optional[str] = None
    username: Optional[str] = None
    activity_type: Optional[str] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    ip_region: Optional[str] = None
    keyword: Optional[str] = None


class ActivityStats(BaseModel):
    """活动统计结果"""
    total: int = 0
    by_type: List[Dict[str, Any]] = Field(default_factory=list)
    by_day: List[Dict[str, Any]] = Field(default_factory=list)
    by_user: List[Dict[str, Any]] = Field(default_factory=list)


class PaginatedActivityResponse(BaseModel):
    """分页活动日志响应"""
    items: List[UserActivityResponse] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20
    total_pages: int = 0


class UserGrowthData(BaseModel):
    """用户增长数据"""
    date: str
    new_users: int = 0
    active_users: int = 0


class RetentionData(BaseModel):
    """留存率数据"""
    cohort: str
    users: int = 0
    d1: float = 0.0
    d7: float = 0.0
    d30: float = 0.0


class DashboardEnhancedData(BaseModel):
    """增强版仪表盘数据"""
    stats: Dict[str, Any] = Field(default_factory=dict)
    user_growth: List[Dict[str, Any]] = Field(default_factory=list)
    daily_active: List[Dict[str, Any]] = Field(default_factory=list)
    retention_table: List[Dict[str, Any]] = Field(default_factory=list)
    activity_distribution: List[Dict[str, Any]] = Field(default_factory=list)
    user_segments: Dict[str, int] = Field(default_factory=dict)
    function_ranking: List[Dict[str, Any]] = Field(default_factory=list)
    stock_ranking: List[Dict[str, Any]] = Field(default_factory=list)
