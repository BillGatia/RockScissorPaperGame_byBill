# 基于[Google MediaPipe](https://github.com/google/mediapipe) 的人机交互石头剪刀布游戏

## 项目初衷：
本项目是本人最近公益参加了某小学科技节活动，想搞点酷酷并且较前沿的项目给小朋友玩玩。
之前看到过类似的石头剪刀布项目，想做一个类似的。

但刷了很久Github也没有找到既部署简单，又页面美观，并且效果优良的项目！很怪！
最后找了一个[识别效果好的](https://github.com/ntu-rris/google-mediapipe)（但是画面很简陋，只有一个imshow的窗口），修修改改出来。

现在将我的版本分享给大家（不敢说有多好，但是起码看起来有一个游戏程序的样子）。

## 效果展示：
* 改进后的效果
![](doc/win.gif)
![](doc/lose.gif)
* 原作者的效果(没有任何页面，只有一个imshow)
![](doc/03_game_rps.gif)

## Installation
* 按照终端或environment文件提示下载python的各种包。
* **注意：** mediapipe最新版本在 Python 3.11 下，已经彻底移除了solutions目录，因此和本项目代码结构不兼容。需降级 mediapipe 到 0.10.0 或 0.10.5。
```
python -m pip uninstall -y mediapipe
python -m pip install mediapipe==0.10.5
```
* 运行程序
```
python ./RPS_GAME.py
```
程序的运行目录应为`./code`。
* 更换胜利或失败时的展示图片，可以在`./data/Gestures`下更换同名图片。


## 如果有帮助到你，请点个小星星star吧！多谢！

