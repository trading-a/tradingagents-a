// MongoDB初始化脚本 - TradingAgents-A v1.0.1
// 创建TradingAgents数据库、用户、集合和索引
// 兼容 mongosh (MongoDB 5.0+) 和旧版 mongo shell

print('开始初始化TradingAgents数据库...');

// 切换到admin数据库
db = db.getSiblingDB('admin');

// 创建应用用户
try {
  db.createUser({
    user: 'tradingagents',
    pwd: 'tradingagents123',
    roles: [
      {
        role: 'readWrite',
        db: 'tradingagentscn'
      }
    ]
  });
  print('✓ 创建应用用户成功');
} catch (e) {
  print('⚠ 用户可能已存在: ' + e.message);
}

// 切换到应用数据库 (.env 中 MONGODB_DATABASE 默认值为 tradingagentscn)
db = db.getSiblingDB('tradingagentscn');

// ===== 创建集合 =====

print('\n创建集合...');

// 用户相关
db.createCollection('users');
db.createCollection('user_sessions');
db.createCollection('user_activities');

// 股票数据
db.createCollection('stock_basic_info');
db.createCollection('stock_financial_data');
db.createCollection('stock_daily_quotes');
db.createCollection('market_quotes');
db.createCollection('stock_news');

// 分析相关
db.createCollection('analysis_tasks');
db.createCollection('analysis_reports');
db.createCollection('analysis_progress');

// 筛选和收藏
db.createCollection('screening_results');
db.createCollection('stock_screening_view');
db.createCollection('favorites');
db.createCollection('tags');

// 系统配置
db.createCollection('system_config');
db.createCollection('model_config');
db.createCollection('sync_status');
db.createCollection('datasource_groupings');

// 日志和统计
db.createCollection('system_logs');
db.createCollection('operation_logs');
db.createCollection('token_usage');

// 消息和通知
db.createCollection('notifications');
db.createCollection('internal_messages');
db.createCollection('social_media_messages');

// 模拟交易
db.createCollection('paper_accounts');
db.createCollection('paper_positions');
db.createCollection('paper_orders');
db.createCollection('paper_trades');
db.createCollection('paper_market_rules');

print('✓ 集合创建完成 (' + db.getCollectionNames().length + ' 个)');

// ===== 创建索引 =====

print('\n创建索引...');

// --- 用户相关索引 ---
db.users.createIndex({ "username": 1 }, { unique: true });
db.users.createIndex({ "email": 1 }, { unique: true, sparse: true });
db.users.createIndex({ "created_at": 1 });

db.user_sessions.createIndex({ "session_id": 1 }, { unique: true });
db.user_sessions.createIndex({ "user_id": 1 });
db.user_sessions.createIndex({ "created_at": 1 }, { expireAfterSeconds: 86400 }); // 24小时过期

db.user_activities.createIndex({ "user_id": 1, "timestamp": -1 });
db.user_activities.createIndex({ "action_type": 1, "timestamp": -1 });

// --- 股票数据索引 ---
// 🔥 联合唯一索引：(code, source) - 允许同一股票有多个数据源
db.stock_basic_info.createIndex({ "code": 1, "source": 1 }, { unique: true });
db.stock_basic_info.createIndex({ "code": 1 });  // 非唯一索引，用于查询所有数据源
db.stock_basic_info.createIndex({ "source": 1 });  // 数据源索引
db.stock_basic_info.createIndex({ "market": 1 });
db.stock_basic_info.createIndex({ "industry": 1 });
db.stock_basic_info.createIndex({ "updated_at": 1 });

db.stock_financial_data.createIndex({ "code": 1, "report_date": 1 });
db.stock_financial_data.createIndex({ "updated_at": 1 });

// 🔥 stock_daily_quotes：历史日K线数据
db.stock_daily_quotes.createIndex(
  { "symbol": 1, "trade_date": 1, "data_source": 1, "period": 1 },
  { unique: true, name: "symbol_date_source_period_unique" }
);
db.stock_daily_quotes.createIndex({ "symbol": 1 }, { name: "symbol_index" });
db.stock_daily_quotes.createIndex({ "trade_date": -1 }, { name: "trade_date_index" });
db.stock_daily_quotes.createIndex(
  { "symbol": 1, "trade_date": -1 },
  { name: "symbol_date_index" }
);

db.market_quotes.createIndex({ "code": 1 }, { unique: true });
db.market_quotes.createIndex({ "updated_at": 1 });

db.stock_news.createIndex({ "code": 1, "published_at": -1 });
db.stock_news.createIndex({ "title": "text", "content": "text" });
db.stock_news.createIndex({ "published_at": -1 });

// --- 筛选视图索引 ---
db.stock_screening_view.createIndex({ "symbol": 1 }, { unique: true, sparse: true });
db.stock_screening_view.createIndex({ "market": 1 });
db.stock_screening_view.createIndex({ "industry": 1 });

// --- 分析任务索引 ---
db.analysis_tasks.createIndex({ "task_id": 1 }, { unique: true });
db.analysis_tasks.createIndex({ "user_id": 1, "created_at": -1 });
db.analysis_tasks.createIndex({ "status": 1, "created_at": -1 });
db.analysis_tasks.createIndex({ "symbol": 1, "created_at": -1 });

// --- 分析报告索引 ---
db.analysis_reports.createIndex({ "task_id": 1 });
db.analysis_reports.createIndex({ "symbol": 1, "created_at": -1 });
db.analysis_reports.createIndex({ "user_id": 1, "created_at": -1 });
db.analysis_reports.createIndex({ "market_type": 1, "created_at": -1 });
db.analysis_reports.createIndex({ "created_at": -1 });

// --- 分析进度索引 ---
db.analysis_progress.createIndex({ "task_id": 1 }, { unique: true });
db.analysis_progress.createIndex({ "updated_at": 1 }, { expireAfterSeconds: 3600 }); // 1小时过期

// --- 筛选结果索引 ---
db.screening_results.createIndex({ "user_id": 1, "created_at": -1 });
db.screening_results.createIndex({ "created_at": -1 });

// --- 收藏索引 ---
db.favorites.createIndex({ "user_id": 1, "symbol": 1 }, { unique: true });
db.favorites.createIndex({ "user_id": 1, "created_at": -1 });

// --- 标签索引 ---
db.tags.createIndex({ "user_id": 1, "name": 1 }, { unique: true });
db.tags.createIndex({ "user_id": 1 });

// --- 系统配置索引 ---
db.system_config.createIndex({ "key": 1 }, { unique: true });

// --- 模型配置索引 ---
db.model_config.createIndex({ "provider": 1, "model_name": 1 }, { unique: true });

// --- 同步状态索引 ---
db.sync_status.createIndex({ "data_type": 1 }, { unique: true });
db.sync_status.createIndex({ "last_sync_at": 1 });

// --- 数据源分组索引 ---
db.datasource_groupings.createIndex(
  { "data_source_name": 1, "market_category_id": 1 },
  { unique: true }
);
db.datasource_groupings.createIndex({ "market_category_id": 1 });

// --- 系统日志索引 ---
db.system_logs.createIndex({ "level": 1, "timestamp": -1 });
db.system_logs.createIndex({ "timestamp": -1 }, { expireAfterSeconds: 604800 }); // 7天过期

// --- 操作日志索引 ---
db.operation_logs.createIndex({ "user_id": 1, "created_at": -1 });
db.operation_logs.createIndex({ "action_type": 1, "created_at": -1 });
db.operation_logs.createIndex({ "created_at": -1 });

// --- Token使用统计索引 ---
db.token_usage.createIndex({ "user_id": 1, "timestamp": -1 });
db.token_usage.createIndex({ "model": 1, "timestamp": -1 });
db.token_usage.createIndex({ "timestamp": -1 });

// --- 通知索引 ---
db.notifications.createIndex({ "user_id": 1, "created_at": -1 });
db.notifications.createIndex({ "user_id": 1, "status": 1 });

// --- 内部消息索引 ---
db.internal_messages.createIndex({ "message_id": 1 }, { unique: true });
db.internal_messages.createIndex({ "symbol": 1, "created_time": -1 });
db.internal_messages.createIndex({ "message_type": 1 });
db.internal_messages.createIndex({ "created_time": -1 });

// --- 社媒消息索引 ---
db.social_media_messages.createIndex({ "message_id": 1 }, { unique: true });
db.social_media_messages.createIndex({ "symbol": 1, "publish_time": -1 });
db.social_media_messages.createIndex({ "platform": 1 });
db.social_media_messages.createIndex({ "publish_time": -1 });

// --- 模拟交易索引 ---
db.paper_accounts.createIndex({ "user_id": 1 }, { unique: true });

db.paper_positions.createIndex({ "user_id": 1, "code": 1 }, { unique: true });
db.paper_positions.createIndex({ "user_id": 1 });

db.paper_orders.createIndex({ "user_id": 1, "created_at": -1 });
db.paper_orders.createIndex({ "user_id": 1 });

db.paper_trades.createIndex({ "user_id": 1, "trade_time": -1 });
db.paper_trades.createIndex({ "user_id": 1 });

db.paper_market_rules.createIndex({ "market": 1 }, { unique: true });

print('✓ 索引创建完成');

// ===== 插入初始数据 =====

print('\n插入初始数据...');

// 插入默认系统配置
db.system_config.insertMany([
  {
    key: 'system_version',
    value: 'v1.0.1',
    description: '系统版本号',
    updated_at: new Date()
  },
  {
    key: 'max_concurrent_tasks',
    value: 3,
    description: '最大并发分析任务数',
    updated_at: new Date()
  },
  {
    key: 'default_research_depth',
    value: 2,
    description: '默认分析深度',
    updated_at: new Date()
  },
  {
    key: 'enable_realtime_pe_pb',
    value: true,
    description: '启用实时PE/PB计算',
    updated_at: new Date()
  }
]);

// 插入模拟交易市场规则初始数据
// 费率参考 A股/港股/美股 实际交易规则
db.paper_market_rules.insertMany([
  {
    market: 'CN',
    name: 'A股',
    currency: 'CNY',
    initial_cash: 1000000,
    stamp_duty: 0.0005,           // 印花税 0.05%（卖出单向）
    commission_rate: 0.00025,     // 佣金 0.025%（最低5元）
    min_commission: 5.0,
    transfer_fee: 0.00002,        // 过户费 0.002%
    min_transfer_fee: 0.0,
    lot_size: 100,                // 每手100股
    price_tick: 0.01,             // 最小变动价位
    price_limit: 0.10,            // 涨跌停 10%
    t_plus: 1,                    // T+1
    short_sell_allowed: false,
    margin_trading_allowed: false,
    trading_hours: '09:30-11:30,13:00-15:00',
    timezone: 'Asia/Shanghai',
    updated_at: new Date()
  },
  {
    market: 'HK',
    name: '港股',
    currency: 'HKD',
    initial_cash: 1000000,
    stamp_duty: 0.0013,           // 印花税 0.13%（买卖双向）
    commission_rate: 0.0003,      // 佣金 0.03%（最低18港币）
    min_commission: 18.0,
    transfer_fee: 0.00002,        // 过户费 0.002%
    min_transfer_fee: 2.0,
    lot_size: 0,                  // 每手股数由股票决定
    price_tick: 0.01,
    price_limit: 0,               // 无涨跌停
    t_plus: 2,                    // T+2
    short_sell_allowed: true,
    margin_trading_allowed: true,
    trading_hours: '09:30-12:00,13:00-16:00',
    timezone: 'Asia/Hong_Kong',
    updated_at: new Date()
  },
  {
    market: 'US',
    name: '美股',
    currency: 'USD',
    initial_cash: 100000,
    stamp_duty: 0,                // 美股无印花税
    commission_rate: 0.00005,     // 佣金 0.005%（最低1美元）
    min_commission: 1.0,
    transfer_fee: 0,              // 无过户费
    min_transfer_fee: 0.0,
    lot_size: 1,                  // 1股起交易
    price_tick: 0.01,
    price_limit: 0,               // 无涨跌停
    t_plus: 2,                    // T+2
    short_sell_allowed: true,
    margin_trading_allowed: true,
    trading_hours: '09:30-16:00',
    timezone: 'America/New_York',
    updated_at: new Date()
  }
]);

print('✓ 初始数据插入完成');

// ===== 验证 =====

print('\n验证数据库初始化...');

var collections = db.getCollectionNames();
print('✓ 集合数量: ' + collections.length);

var indexes = 0;
collections.forEach(function(collName) {
  indexes += db.getCollection(collName).getIndexes().length;
});
print('✓ 索引数量: ' + indexes);

var configCount = db.system_config.count();
print('✓ 系统配置数量: ' + configCount);

var rulesCount = db.paper_market_rules.count();
print('✓ 模拟交易规则数量: ' + rulesCount);

print('\n========================================');
print('TradingAgents-A 数据库初始化完成！');
print('========================================');
print('版本: v1.0.1');
print('数据库: tradingagentscn');
print('用户: tradingagents');
print('密码: tradingagents123');
print('集合数: ' + collections.length);
print('索引数: ' + indexes);
print('========================================');
