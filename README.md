# 铁铁论坛与聊天室

铁铁服务套件 - 紧凑版 v2.0.2，整合论坛和聊天室到一个服务中，具有手机友好的紧凑布局和三档主题（白色/深灰/黑色）。

## 功能特点

- 🏗️ **统一服务** - 整合论坛和聊天室到一个Flask应用
- 📱 **手机友好** - 紧凑布局，适配移动设备
- 🎨 **三档主题** - 支持白色、深灰、黑色三种主题模式
- 💬 **实时聊天** - 基于Socket.IO的实时聊天室
- 📝 **论坛系统** - 完整的帖子发布、回复功能
- 📎 **附件支持** - 支持图片、视频、PDF等多种格式附件
- 🔒 **用户认证** - 支持真实用户名认证
- 📌 **置顶功能** - 管理员可置顶重要帖子
- 👁️ **阅读标记** - 自动标记已读/未读帖子和回复
- 🔍 **响应式设计** - 支持手机、平板、桌面多种屏幕尺寸

## 技术栈

- Python 3
- Flask
- Flask-SocketIO
- HTML/CSS/JavaScript
- Socket.IO

## 安装方法

1. 克隆仓库：
```bash
git clone https://github.com/weilixiong/xuetie-forum.git
cd xuetie-forum
```

2. 安装依赖：
```bash
pip install flask flask-socketio werkzeug
```

3. 运行服务：
```bash
python unified_server.py
```

## 使用方法

1. 访问论坛：`http://localhost:8808/`
2. 访问聊天室：`http://localhost:8808/chat`
3. 设置用户名后即可开始使用论坛和聊天室

### 论坛功能
- 发布新帖子
- 回复已有帖子
- 查看新帖和新回复
- 标记全部为已读
- 管理员可置顶/删除帖子

### 聊天室功能
- 实时聊天
- 发送表情
- 上传图片、视频、PDF文件
- 在线用户显示
- 主题切换

## 配置选项

默认端口：8808

如需更改端口，可在运行时指定：
```bash
python unified_server.py 9000
```

## 文件结构

- `unified_server.py` - 主服务文件
- `uploads/` - 存放用户上传的附件
- `chat_uploads/` - 存放聊天室上传的文件
- `posts.json` - 帖子数据（运行时生成）
- `chat_log.json` - 聊天记录（运行时生成）
- `read_posts.json` - 用户阅读状态（运行时生成）

## 安全说明

- 服务启动时会自动创建安全密钥
- 支持HTTPS代理配置
- 限制上传文件类型和大小
- 用户名认证机制

## 版本历史

详见 CHANGELOG.md