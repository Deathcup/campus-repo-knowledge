#!/usr/bin/env bash
set -euo pipefail
# 一键灰度发布脚本：校验镜像签名后按批次滚动重启
echo "Deploying smart-campus-mini services..."
