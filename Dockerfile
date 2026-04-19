FROM openmanus-test:latest

WORKDIR /app/OpenManus

COPY requirements.txt .
RUN uv pip install --system --prerelease=allow -r requirements.txt

# 复制更新后的代码
COPY . .

CMD ["python", "run_flow.py"]
