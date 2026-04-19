FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y curl ca-certificates && rm -rf /var/lib/apt/lists/*

RUN ARCH=$(dpkg --print-architecture) && \
    if [ "$ARCH" = "amd64" ]; then BINARY="daytona-linux-amd64"; \
    elif [ "$ARCH" = "arm64" ]; then BINARY="daytona-linux-arm64"; \
    else exit 1; fi && \
    # 關鍵：使用官方 download 域名，這會重新定向到包含 Server 功能的正確版本
    curl -L -o /usr/local/bin/daytona "https://daytona.io" && \
    chmod +x /usr/local/bin/daytona

# 設置數據目錄
ENV DAYTONA_CONFIG_DIR=/var/lib/daytona
EXPOSE 3986
ENTRYPOINT ["/bin/sh", "-c", "daytona serve || daytona server || daytona daemon || daytona"]
