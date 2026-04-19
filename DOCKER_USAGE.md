# OpenManus Docker 使用说明

## 前置准备
1. 确保已安装Docker和Docker Compose
2. 配置好config/config.toml文件（参考config/config.example.toml）

## 快速启动
### 方式一：docker-compose（推荐）
```bash
# 构建并启动容器
docker-compose up --build

# 后台运行
docker-compose up -d --build

# 查看日志
docker-compose logs -f

# 进入容器交互
docker-compose exec openmanus bash

# 停止容器
docker-compose down
```

### 方式二：直接使用Docker命令
```bash
# 构建镜像
docker build -t openmanus .

# 运行容器（挂载本地目录）
docker run -it --net=host -v $(pwd):/app/OpenManus openmanus

# 后台运行
docker run -d --net=host -v $(pwd):/app/OpenManus openmanus

# 查看运行中的容器
docker ps

# 进入容器
docker exec -it <container_id> bash
```

## 功能说明
1. **目录映射**：本地项目目录完全映射到容器内，本地代码修改会立即同步到容器，无需重新构建镜像
2. **依赖缓存**：使用volume缓存uv安装的依赖包，避免重复下载，提升构建速度
3. **网络模式**：使用host网络模式，方便容器访问本地运行的API服务和其他资源
4. **交互支持**：保持终端交互能力，可以直接输入指令与Agent交互

## 启动不同模式
默认启动多Agent模式（run_flow.py），如果需要切换其他模式：

### 方法1：修改docker-compose.yml中的command
```yaml
services:
  openmanus:
    # 标准模式
    command: python main.py
    # 或者MCP工具模式
    # command: python run_mcp.py
```

### 方法2：启动时覆盖命令
```bash
# 标准模式
docker-compose run --rm openmanus python main.py

# MCP工具模式
docker-compose run --rm openmanus python run_mcp.py
```

## 注意事项
1. 首次构建会下载依赖和playwright浏览器，耗时较长，请耐心等待
2. config.toml文件需要在本地配置好，容器会直接使用本地的配置文件
3. 如果需要使用浏览器自动化功能，playwright已经在容器内预装了所需的浏览器和依赖
4. 开发时建议使用docker-compose方式，修改代码后无需重启容器即可生效
