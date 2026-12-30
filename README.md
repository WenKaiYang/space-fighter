# 宇宙战斗机大战

一个基于 Three.js 的太空射击小游戏，单文件实现，无需构建。

## 在线试玩

https://wenkaiyang.github.io/space-fighter/

## 历史版本

- 版本列表：<https://wenkaiyang.github.io/space-fighter/versions.html>
- 默认打开最新版；也可以通过 URL 参数切换：
  - `?v=v1`：打开第 1 个归档版本（`?v=1` 也可以）
  - `?version=提交SHA`：按完整或短提交号打开对应版本
  - `?v=latest`：明确打开最新版

推送到 `main` 后，GitHub Actions 会把当前游戏入口归档到 `versions/`，并更新 `versions.json`。

## 本地运行

直接用浏览器打开 `index.html` 即可（或起一个静态服务器）：

```bash
python -m http.server 8000
# 打开 http://localhost:8000
```

## 操作说明

| 按键 | 功能 |
| --- | --- |
| 方向键 / 鼠标拖动 | 转向（点击画面可锁定鼠标） |
| W / S | 前进 / 后退 |
| A / D | 左右平移 |
| 空格 / K | 上升 / 下降 |
| V / U | 发射黑洞弹 |
| L | 释放巨型黑洞 |
| M | 呼叫支援 |
| Z | 切换视角 / 方向仪表 |
| B | 切换训练场 |
| O | 血量耗尽后启动一次最后分身，满血并获得 60 秒保护 |
| R | 结束后重开 |

最后一波最终指挥官残血时，驾驶战机贴近黑洞核心并引发 L 爆炸，可触发一次性同归于尽演出。

## 技术说明

- 全部代码内联在 `index.html` 中（Three.js 通过 CDN 引入）
- 敌机视图对象池 + 动态几何体/材质释放，避免长时间游玩内存增长
- 分块加载星球与陨石带，按玩家位置动态生成与回收

## License

MIT
