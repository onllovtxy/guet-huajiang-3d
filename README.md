# 桂林电子科技大学 · 花江校区 3D 校园漫游

基于 **Blender** 程序化建模与 **Three.js WebGL** 打造的桂林电子科技大学（GUET）花江校区交互式 3D 复原场景，支持直接在浏览器中零构建打开漫游。

- 🌐 **GitHub Pages 链接**：[https://onllovtxy.github.io/guet-huajiang-3d/](https://onllovtxy.github.io/guet-huajiang-3d/)
- ⚡ **即时网页预览（免配置直接打开）**：[https://htmlpreview.github.io/?https://github.com/onllovtxy/guet-huajiang-3d/blob/main/index.html](https://htmlpreview.github.io/?https://github.com/onllovtxy/guet-huajiang-3d/blob/main/index.html)

## 还原的主要校园地标
- **南大门与校名巨石**：石灰岩巨石与竖排金色「桂林电子科技大学」校名
- **中轴大道与师生情广场**：「正德厚学 笃行致新」校训石与林荫主轴
- **花江校区图书馆**：竖向混凝土格栅、玻璃中庭、金色「圖書館 / LIBRARY」与阶梯喷泉广场
- **相思湖、思贤湖与亲水栈桥**：环岛水系、白色护栏木栈桥、圣人山与鸿亭/远亭
- **教学楼群与逸夫科技楼**：一教~四教、十六教、行政办公楼、红砖逸夫科技楼
- **生活与运动区**：西区/北区田径场、篮球场、体育馆、商业街及弧形排布的怡园/沁园/馨园/雅园宿舍区
- **花江大桥与花江慧谷**：跨江大桥、科研建筑群与环绕校园的桂林喀斯特峰林

## 网页交互说明
- **视角切换**：底部快捷栏一键飞往「全景鸟瞰」「花江图书馆」「相思湖畔」「南大门校名石」「校园总览」
- **自由漫游**：鼠标左键旋转、滚轮缩放、右键平移；点击 3D 悬浮地标标签即可直达
- **光影切换**：右上角支持「金色午后」「晴朗正午」「暮色微澜」三种氛围

## 本地使用 Blender 重新构建
```bash
OUT_DIR=./dist SKIP_RENDER=1 EXPORT_GLB=1 blender --background --python scripts/build_guet_huajiang.py
```
