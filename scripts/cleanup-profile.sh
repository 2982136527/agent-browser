#!/usr/bin/env bash
# 临时 Profile 清理参考脚本（规划占位）
# 用途：删除指定会话临时 Profile 目录及其缓存、站点存储残留。
# 用法: ./cleanup-profile.sh <profile-dir>

set -euo pipefail

PROFILE_DIR="${1:-}"

if [[ -z "${PROFILE_DIR}" ]]; then
  echo "usage: $0 <profile-dir>" >&2
  exit 1
fi

if [[ ! -d "${PROFILE_DIR}" ]]; then
  echo "profile dir not found: ${PROFILE_DIR}" >&2
  exit 0
fi

# 清理缓存目录（存在才删）
for sub in \
  "Cache" \
  "Code Cache" \
  "GPUCache" \
  "Media Cache" \
  "Service Worker"; do
  target="${PROFILE_DIR}/${sub}"
  if [[ -d "${target}" ]]; then
    rm -rf "${target}"
  fi
done

# 整份会话 Profile 销毁（取消下面注释即删除目录本身）
# rm -rf "${PROFILE_DIR}"

echo "cleaned: ${PROFILE_DIR}"
