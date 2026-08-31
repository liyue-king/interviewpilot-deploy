# ══════════════════════════════════════════════════════
# InterviewPilot — Elasticsearch 自定义镜像
# ══════════════════════════════════════════════════════
# 官方 ES 镜像默认不带 IK 中文分词插件，而项目索引 mapping
# 使用 ik_max_word 分析器（题目语义索引 + 简历分片索引）。
# 此镜像在官方镜像基础上安装 analysis-ik 插件，版本必须与
# ES 版本精确匹配（v8.15.3 ↔ 8.15.3）。
#
# 构建失败排查:
#   1. 网络无法访问 GitHub → 改用镜像: https://get.infini.cloud/es/analysis-ik/8.15.3
#   2. 版本不匹配 → 同步修改本文件与 docker-compose.yml 的 ES 版本
# ══════════════════════════════════════════════════════

FROM elasticsearch:8.15.3

# 安装 IK 中文分词插件（--batch 跳过交互确认）
RUN bin/elasticsearch-plugin install --batch \
    https://github.com/infinilabs/analysis-ik/releases/download/v8.15.3/analysis-ik-8.15.3.zip
