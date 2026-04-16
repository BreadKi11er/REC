# MySQL 接入说明（论坛 / 用户 / 管理员 / 新闻）

当前门户模块支持双后端：`SQLite` 和 `MySQL`。
如果你希望把论坛用户、管理员审核信息和新闻数据放到 MySQL，按以下步骤操作。

## 1. 准备 MySQL 数据库与账号

先确认 MySQL 服务已启动，然后执行：

```sql
CREATE DATABASE IF NOT EXISTS acg_portal CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'acg_portal'@'localhost' IDENTIFIED BY '你的密码';
GRANT ALL PRIVILEGES ON acg_portal.* TO 'acg_portal'@'localhost';
FLUSH PRIVILEGES;
```

## 2. 安装 Python 依赖

后端需要 `PyMySQL`：

```powershell
& 'D:\Program\miniconda3\envs\bishe\python.exe' -m pip install PyMySQL
```

## 3. 配置环境变量并启动后端

```powershell
$env:PORTAL_DB_BACKEND='mysql'
$env:PORTAL_DB_HOST='127.0.0.1'
$env:PORTAL_DB_PORT='3306'
$env:PORTAL_DB_NAME='acg_portal'
$env:PORTAL_DB_USER='acg_portal'
$env:PORTAL_DB_PASSWORD='你的密码'

& 'D:\Program\miniconda3\envs\bishe\python.exe' app.py
```

启动时会自动完成：
- 建库建表（若不存在）
- 默认分类写入
- 默认账号写入（`demo / demo123456`、`admin / admin123456`）

## 4. 迁移现有 SQLite 数据到 MySQL（可选）

如果你已有 `acg_portal.sqlite3` 里的论坛/新闻数据，执行：

```powershell
& 'D:\Program\miniconda3\envs\bishe\python.exe' migrate_portal_sqlite_to_mysql.py `
  --sqlite-path acg_portal.sqlite3 `
  --mysql-host 127.0.0.1 `
  --mysql-port 3306 `
  --mysql-name acg_portal `
  --mysql-user acg_portal `
  --mysql-password '你的密码'
```

默认会先清空 MySQL 目标表再导入。
如果你不想清空，增加参数 `--no-truncate`。

## 5. 常见问题排查

- `pymysql_not_installed`：未安装 `PyMySQL`。
- `Access denied`：用户名/密码或主机权限不正确。
- `Unknown database`：数据库名不对，或账号无建库权限。
- 中文乱码：确认数据库字符集是 `utf8mb4`。

## 6. 切回 SQLite

```powershell
$env:PORTAL_DB_BACKEND='sqlite'
Remove-Item Env:PORTAL_DB_HOST,Env:PORTAL_DB_PORT,Env:PORTAL_DB_NAME,Env:PORTAL_DB_USER,Env:PORTAL_DB_PASSWORD -ErrorAction SilentlyContinue
```

切回后数据会写回项目目录下的 `acg_portal.sqlite3`。
