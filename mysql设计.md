# 吃货废物导航 — MySQL 5.7 数据库设计与技术需求

> 目标：为项目提供面向 MySQL 5.7 的详细数据库设计、建表 DDL、索引策略、性能调优、备份与运维建议，便于后端（FastAPI + SQLAlchemy）实现与部署。

---

## 目录

- 总体设计原则
- 字符集与引擎选择
- 主表设计（DDL 示例）
- 索引策略与查询优化建议
- 分表/分区与归档策略
- 事务、隔离级别与并发控制
- 备份、恢复与高可用方案
- 性能调优（MySQL 5.7 具体参数建议）
- 监控与慢查询分析
- 与应用（FastAPI/SQLAlchemy）集成建议
- 迁移与兼容性注意事项

---

## 总体设计原则

- 使用 InnoDB 引擎（支持事务、行级锁、外键）
- 主键使用自增 `BIGINT UNSIGNED`（兼顾扩展）；部分高并发表可考虑 `BIGINT` + 雪花ID
- 推荐使用 `utf8mb4` 字符集与 `utf8mb4_unicode_ci` 排序规则，确保 emoji 支持
- 对高写入量日志类表（行为日志、pv）采用分表/归档策略，避免单表无限增长
- 避免在数据库层频繁做复杂推荐计算，优先做数据采集与预计算，推荐计算放到离线/实时 ML 服务

---

## 字符集与引擎选择

- 数据库默认字符集：`utf8mb4`，排序：`utf8mb4_unicode_ci`
- 表引擎：`InnoDB`
- 注意：MySQL 5.7 对 JSON 类型有支持，但为兼容性与可读性，建议对业务关键字段使用标准列；仅在确有必要时使用 JSON 类型（5.7 的 JSON 支持有限，且索引能力弱）

示例 db 配置建议（my.cnf 关键项，可部署时调整）：

```
[mysqld]
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci
default_storage_engine = InnoDB
sql_mode=STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION
```

---

## 主表设计（DDL 示例）

下面提供项目核心表的 DDL（已兼顾 MySQL 5.7 特性与通用实践），包含备注、索引建议与字段说明。

1) `user` 表 — 用户基础信息

```sql
CREATE TABLE `user` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `phone` VARCHAR(32) DEFAULT NULL,
  `email` VARCHAR(128) DEFAULT NULL,
  `password_hash` VARCHAR(256) NOT NULL,
  `nickname` VARCHAR(64) DEFAULT NULL,
  `avatar` VARCHAR(255) DEFAULT NULL,
  `preferences` TEXT, -- 可存序列化偏好，或使用关联表
  `role` VARCHAR(32) DEFAULT 'user',
  `is_deleted` TINYINT(1) DEFAULT 0,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_phone` (`phone`),
  UNIQUE KEY `uk_user_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

说明：`preferences` 可考虑另外建 `user_preference` 表以便做索引与结构化查询。

2) `merchant` 表 — 商家

```sql
CREATE TABLE `merchant` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(200) NOT NULL,
  `address` VARCHAR(500),
  `phone` VARCHAR(64),
  `category` VARCHAR(64),
  `longitude` DECIMAL(10,6),
  `latitude` DECIMAL(10,6),
  `rating` DECIMAL(3,2) DEFAULT 0.00,
  `rating_count` INT UNSIGNED DEFAULT 0,
  `is_open` TINYINT(1) DEFAULT 1,
  `meta` TEXT,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_merchant_category` (`category`),
  KEY `idx_merchant_location` (`latitude`,`longitude`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

说明：地理查询建议使用外部服务（Elasticsearch）或基于 Redis Geo 作近邻召回，MySQL 的经纬度计算效率有限。

3) `dish` 表 — 菜品

```sql
CREATE TABLE `dish` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `merchant_id` BIGINT UNSIGNED NOT NULL,
  `name` VARCHAR(200) NOT NULL,
  `price` DECIMAL(10,2) DEFAULT 0.00,
  `tags` VARCHAR(255),
  `image` VARCHAR(255),
  `is_available` TINYINT(1) DEFAULT 1,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_dish_merchant` (`merchant_id`),
  CONSTRAINT `fk_dish_merchant` FOREIGN KEY (`merchant_id`) REFERENCES `merchant` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

4) `review` 表 — 评价

```sql
CREATE TABLE `review` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `merchant_id` BIGINT UNSIGNED NOT NULL,
  `dish_id` BIGINT UNSIGNED DEFAULT NULL,
  `rating` TINYINT UNSIGNED NOT NULL,
  `content` TEXT,
  `images` TEXT,
  `is_deleted` TINYINT(1) DEFAULT 0,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_review_user` (`user_id`),
  KEY `idx_review_merchant` (`merchant_id`),
  KEY `idx_review_user_merchant` (`user_id`,`merchant_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

5) `behavior_log` 表 — 行为事件（高写表）

```sql
CREATE TABLE `behavior_log` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` BIGINT UNSIGNED NOT NULL,
  `action` VARCHAR(64) NOT NULL,
  `target_type` VARCHAR(32),
  `target_id` BIGINT UNSIGNED,
  `properties` TEXT,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_behavior_user` (`user_id`),
  KEY `idx_behavior_action_time` (`action`,`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

说明：`behavior_log` 建议按时间或者 uid 做分表（按月/按周），或使用外部日志系统（Kafka）做流水线，再导入 OLAP 存储。

6) `recommend_model` 表 — 模型版本信息

```sql
CREATE TABLE `recommend_model` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(128) NOT NULL,
  `version` VARCHAR(64) NOT NULL,
  `meta` TEXT,
  `metrics` TEXT,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_model_name_version` (`name`,`version`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 索引策略与查询优化建议

- 为常用筛选与排序字段建索引（例如：`merchant(category, rating)`、`dish(merchant_id, price)`）
- 使用覆盖索引减少回表（SELECT 列尽量包含索引字段）
- 避免在索引字段上使用函数（例如：不要在 WHERE 上包裹 `DATE(created_at)`）
- 对于热表（商家、菜品）保持必要的单列索引；对联合查询建立联合索引，顺序按查询条件顺序设计
- 定期使用 `EXPLAIN` 检查慢查询并加索引或优化 SQL

示例：常见查询与建议索引

- 场景：按距离+评分查询附近商家 — 推荐先通过 geo-近邻召回（Redis GEO 或 ES），再在 MySQL 上做精排
- 场景：按用户 id 查询行为 — `idx_behavior_user (user_id, created_at)` 支持时间范围查询

---

## 分表/分区与归档策略

- 行为日志与历史数据应按时间分区或分表（例如：`behavior_log_202512`）
- 推荐使用应用侧路由或中间件透明路由到分表；也可使用 MySQL 分区（RANGE 或 HASH），但运维与迁移相对复杂
- 归档策略：定期将 N 个月前的冷数据导出到备份库或数据仓库（Hive / ClickHouse / OLAP）以降低主库压力

建议：
- 对于实时性要求不高的统计，采用离线 ETL 到 OLAP（ClickHouse / Presto），不要在 OLTP 库做大规模聚合

---

## 事务、隔离级别与并发控制

- 默认隔离级别 `REPEATABLE-READ`（MySQL 默认），对于大多数业务可用
- 关键操作（订单、余额变更）需使用短事务并发控制，避免长事务导致 InnoDB 锁等待
- 对并发更新场景可使用乐观锁（`version` 字段）或悲观锁（`SELECT ... FOR UPDATE`）

示例：乐观锁字段

```sql
ALTER TABLE merchant ADD COLUMN `version` INT UNSIGNED DEFAULT 0;

-- 更新时：
UPDATE merchant SET rating = ?, version = version + 1 WHERE id = ? AND version = ?;
```

---

## 备份、恢复与高可用方案

1. 备份策略
   - 周备份 + 日增量备份（mysqldump 或 xtrabackup）
   - 备份文件存储到独立存储（对象存储 S3 / OSS）并校验

2. 恢复演练
   - 定期演练恢复流程（从备份恢复到测试环境）以确认 RTO/RPO

3. 高可用
   - 主从复制（基于 binlog）+ 自动故障转移（MHA / Orchestrator）
   - 或使用 MySQL Group Replication / Galera（复杂度更高）

注意：MySQL 5.7 推荐使用异步复制或半同步复制，根据业务耐久性需求调整 `innodb_flush_log_at_trx_commit` 与 `sync_binlog`

---

## 性能调优（MySQL 5.7 具体参数建议）

以下参数需结合实例内存与业务负载调整，示例仅作参考：

- `innodb_buffer_pool_size`：设置为物理内存的 60%-80%（如果只运行 MySQL）
- `innodb_log_file_size`：较大日志文件（例如 512M - 1G）有助于写性能，但恢复时间变长
- `innodb_flush_log_at_trx_commit`：生产建议设置为 1（最安全），可在可接受丢失小量事务的前提下设为 2 提升性能
- `sync_binlog`：对于严格一致性设为 1；对性能要求高可调高，但风险为少量 binlog 丢失
- `max_connections`：根据应用连接池设置（建议 200-1000）并监控实际连接数
- 关闭 query_cache（在 5.7 中已被建议禁用），使用 Redis 做热点缓存

示例 my.cnf 调优片段：

```
[mysqld]
innodb_buffer_pool_size = 8G
innodb_log_file_size = 512M
innodb_flush_log_at_trx_commit = 1
sync_binlog = 1
max_connections = 500
long_query_time = 1
slow_query_log = 1
slow_query_log_file = /var/log/mysql/slow.log
```

---

## 监控与慢查询分析

- 开启慢查询日志并定期分析（`pt-query-digest` / `mysqldumpslow`）
- 采集指标（CPU、内存、InnoDB buffer pool、QPS、慢查询数）到 Prometheus 并在 Grafana 展示
- 警报规则：慢查询速增、连接数接近上限、InnoDB buffer pool 命中率下降、磁盘 I/O 激增

---

## 与应用（FastAPI/SQLAlchemy）集成建议

- 使用数据库连接池（SQLAlchemy，通过 `pool_size` 与 `max_overflow` 配置）
- 推荐在后端统一管理 session（FastAPI 依赖注入），避免在请求外泄漏 session
- 使用 Alembic 管理数据库迁移脚本，所有 schema 变更都通过 migration 执行
- 对于高并发写入场景（behavior_log），优先写入到消息队列（Kafka / Redis stream）再异步落库

示例 SQLAlchemy 连接字符串（PyMySQL）：

```py
DATABASE_URL = "mysql+pymysql://user:pass@host:3306/foodnav?charset=utf8mb4"
```

连接池建议（SQLAlchemy）：

```py
engine = create_engine(DATABASE_URL, pool_size=20, max_overflow=40, pool_recycle=3600)
```

---

## 迁移与兼容性注意事项

- 如果未来可能升级 MySQL 8，避免使用 5.7 限制过多的特性（保持 SQL 标准、不要依赖仅 8.0 有的函数）
- JSON 字段与全文索引：MySQL 5.7 支持 JSON，但全文索引等能力不如 8.0 或专用搜索引擎（ES）
- 在变更主键或大规模表结构变更前，先在测试环境做完整迁移演练

---

## 交付物与下一步建议

- 已提供：核心表 DDL 示例、索引策略、分表/分区/归档建议、备份恢复与高可用方案、性能调优与监控建议
- 建议接下来完成的工作：
  1. 根据业务流量评估 `innodb_buffer_pool_size` 与 `max_connections` 的初始值
  2. 基于 `behavior_log` 的写入量决定是否采用分表或队列落库策略
  3. 使用 Alembic 生成初始 migration 脚本并在测试环境演练恢复

---

## 我可以继续为你做的事

- 生成对应的 Alembic migration 文件与 SQLAlchemy 模型代码骨架
- 将 `behavior_log` 按月自动分表的脚本与路由示例写好
- 生成一个用于本地启动的 `docker-compose` MySQL 5.7 实例并演示建表

请选择下一步（例如：生成 Alembic 脚本 / 生成分表脚本 / 启动本地 MySQL 实例并建表）。
