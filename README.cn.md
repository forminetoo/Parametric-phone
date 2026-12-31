# Parametric — Phone / Single-File Edition

简体中文 | [English](README.en.md)

> [!IMPORTANT]
> **非官方 · 开源免费 · 请勿冒充商业软件**
>
> - **非官方衍生版**：本项目由个人基于上游 `HeyPuter/everything` 的 `src/parametric` 修改打包，**与 Puter Technologies Inc.、Dassault Systèmes（SolidWorks）、Siemens（Parasolid）无任何隶属、授权、合作或背书关系**；文中出现的商标仅用于说明兼容性，权利归各自所有人。
> - **开源免费**：以 **AGPL-3.0-only** 公开发布，任何人均可自由使用、修改、再分发，软件本体**不收费、不提供独占授权、不含商业技术支持**。作者仅提供本文件，不对用途和结果作担保。
> - **不得冒充商业软件**：**禁止**将本软件包装成「SolidWorks / 商业 CAD 的破解版、授权版、绿色版或官方版」出售或宣传，禁止隐瞒其开源来源、虚假标注自研或收取软件本体费用；由此产生的侵权、虚假宣传或平台违规责任由行为人自负。可收费的仅为部署、定制、教学等独立人力服务，且须遵守 AGPL-3.0 与所在平台规则。

浏览器里的参数化 3D CAD/CAM（草图约束、特征建模、装配、钣金、焊件、曲面、CAM、有限元分析、STEP/IGES/STL 导入导出），打包成**一个可直接双击打开的 HTML 文件**，并针对手机触屏做了优化。

> **来源与许可**：本项目衍生自 [HeyPuter/everything](https://github.com/heyputer/everything) 的 `src/parametric`，由 Parametric contributors 以 **GNU Affero General Public License v3.0 (AGPL-3.0-only)** 发布。本分发版为修改后的衍生作品，同样以 AGPL-3.0 开源。详见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。
>
> **为什么不是 MIT？** 上游仓库根目录的 `LICENSE` 是 MIT（Puter Technologies Inc.），所以 GitHub 页面显示 MIT；但 `src/parametric/` 子目录自带独立的 `AGPL-3.0-only` 许可文件，`package.json` 也声明 `"license": "AGPL-3.0-only"`。本项目基于该子目录，遵循更严格的 AGPL-3.0-only。本项目为非官方衍生版，与 Puter Technologies Inc. 无隶属或背书关系。

---

## 快速开始

**直接双击 `parametric-phoneV1.0.html`**，用浏览器（Chrome / Edge / Safari）打开即可，无需安装 Node.js、无需启动服务器、无需联网、无需账号。

- 单文件自包含：主程序、5 个 Web Worker、以及 23 MB 的 OpenCascade 几何内核（WASM）全部内联在一个 HTML 里。
- 启动页可点 `Mounting Bracket` / `Pipe Flange` 等内置示例快速体验。
- 若部署到 GitHub Pages 等 **https 站点**，会获得真实 origin，浏览器原生本地保存（OPFS）与文件选择器将自动启用，体验更完整。

## 手机界面预览

<p align="center">
  <img src="mobile-screenshot.jpg" width="320" alt="手机端打开 STEP 装配模型 AS1_AP203_TEST 的界面">
</p>

*手机端实拍：在浏览器中打开 `AS1_AP203_TEST` STEP 装配模型，可见优化后的紧凑标题栏、工具栏、按内容自适应的属性面板与底部视图切换栏。*

## 本版相对上游的改动

1. **单文件化打包**：`build_single_html.py` 对 `npm run build` 的 `dist/` 产物做后处理，将 WASM 以 `data:application/wasm;base64` 内联、Worker 转为 classic Blob Worker、动态 chunk 转为共享 ESM Blob，使整个应用可在 `file://` 下运行。**未修改任何 TypeScript 源码。**
2. **手机端界面优化**（仅在 `@media (max-width:760px)` / 粗指针下生效，桌面端不变）：收紧标题栏让文档名完整显示、工具栏更紧凑、启动页卡片单列、刘海安全区与禁止误缩放、一次性手势提示、PropertyManager 属性面板按内容自适应高度 + 醒目折叠按钮，避免遮挡 3D 模型。
3. **保存默认导出 STEP（`.step`）**：`file://` 下浏览器禁止持久化本地存储，原保存会报 "Could not save"。本版改为点保存自动下载标准 STEP 文件（SolidWorks / Fusion / CATIA 可直接打开），并显示友好成功提示；菜单里的 `Download Part File` 仍导出可再编辑的 `.parametric` 文件。

## 手机操作

- **单指拖动**旋转视角，**双指**缩放 / 平移。
- 底部栏 `Tree / Model / Drawing` 切换视图；左侧设计树以抽屉形式从底部滑出。
- 编辑特征时弹出的属性面板默认按内容收缩，不挡模型；点面板右上角 **∨** 可折叠到最小，点 **×** 关闭。

## 保存与打开

| 需求 | 操作 | 格式 |
|---|---|---|
| 交给 SolidWorks 等 CAD | 点软盘**保存** | `.step`（STEP AP242，标准实体） |
| 留着自己回头继续改 | 菜单 `Download Part File` | `.parametric`（含完整特征历史） |
| 重新打开已保存文件 | `Open from device` 选文件 | `.parametric` / `.step` / `.igs` / `.sldprt` |

> 通过 `file://` 打开时，受浏览器 opaque origin 限制，OPFS 本地零件库不可用，保存走「下载文件」；`Open from device` 使用通用 `<input type=file>`，仍可正常读取本地文件。部署为 https 网页后 OPFS 自动恢复可用。
>
> STEP 导入 SolidWorks 后为「导入实体」，不含 Parametric 的特征历史——这与本项目读取 `.sldprt` 时只导入实体、不读特征历史是对称的。

## 从源码重建

```bash
npm install
npm run build          # 类型检查 + 许可检查 + 生成 dist/
python build_single_html.py   # 由 dist/ 生成 parametric-single.html，重命名为 parametric-phoneV1.0.html
```

`build_single_html.py` 顶部按文件名引用 `dist/assets/` 下各产物；若上游或依赖版本变化导致哈希文件名不同，需相应更新脚本中的文件名常量。

## 第三方许可与可替换内核

本软件包含第三方组件，各自许可全文见 [`licenses/`](licenses/)（清单见 `THIRD_PARTY_NOTICES.txt`）。

其中 OpenCascade 几何内核（`replicad-opencascadejs` 1.1.0）为 **LGPL-2.1-only**，以独立可替换的 WebAssembly 模块形式提供。为便于替换，本仓库在 `kernel/` 附上原始 `replicad_single-*.wasm` 模块；你可以用相同接口的自行构建版本替换它后重新打包。

## 目录结构

```
parametric-phoneV1.0.html    ← 单文件应用（双击即用，主交付物，文件头内含许可/署名声明）
build_single_html.py         ← 单文件打包脚本
LICENSE / NOTICE             ← AGPL-3.0 许可与修改/署名声明
README.md                    ← GitHub 首页语言入口页（链接到中/英文版）
mobile-screenshot.jpg        ← 上方手机界面实拍图
UPSTREAM_README.md           ← 上游原始 README
src/ public/ index.html      ← 完整对应源码（AGPL 要求）
package.json / package-lock.json / tsconfig.json / vite.config.ts ... ← 构建配置
tests/ tools/ dev/           ← 测试（1017 个）与辅助脚本
licenses/                    ← 第三方许可全文
kernel/                      ← 可替换的 OpenCascade WASM 内核
run_parametric.bat           ← Windows 本地开发一键启动（需 node_modules）
```
