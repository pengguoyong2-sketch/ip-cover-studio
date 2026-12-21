# IP Cover Studio

**用自己的形象、两套内置角色或纯文字与物件，设计公众号、小红书和视频封面。**

任何人都可以免费下载。离线工作台提供 26 款风格和 8 种画幅，可以直接复制提示词，也可以把整个技能交给 AI 客户端使用。生成插画需要生图服务，费用取决于所选服务。

<p>
  <img width="49%" src="docs/S02.webp" alt="S02 白底巨字">
  <img width="49%" src="docs/S03.webp" alt="S03 立体层叠纸雕">
  <img width="49%" src="docs/S23.webp" alt="S23 宣纸山水">
  <img width="49%" src="docs/S26.webp" alt="S26 深色应用视窗">
</p>

**[下载完整安装包](https://github.com/pengguoyong2-sketch/ip-cover-studio/releases/latest/download/ip-cover-studio.zip)**　·　[备用 ZIP](https://github.com/pengguoyong2-sketch/ip-cover-studio/archive/refs/heads/main.zip)

解压后打开 **gallery.html**。不用登录就能比较 26 张 AI 样图，选方向、改文案、复制网页提示词或 Agent 指令。在支持 SKILL.md 的客户端导入整个 ip-cover-studio 文件夹即可使用。不同版本不要同名同时启用。

## 制作第一张封面

1. **检查。** 请客户端“使用 ip-cover-studio，检查我的图片参考、生图和本地裁切能力，告诉我哪些可以直接用”。如果暂时不能生图，可以先在画廊试选款。
2. **选人。** 可以使用自己的照片或角色三视图，或从 assets 中选一位体验角色。在线生图时要另附图片。浏览器选择的本地文件不会自动上传，复制指令只会复制文字。为他人制作封面前先确认素材授权。
3. **对照。** “为《把每周的读书笔记变成文章》拟一个短标题、一条补充说明和一个栏目名。按 S02 白底巨字和 S03 立体层叠纸雕各做一张 2.35:1 横图。人物避开汉字的主笔画。”在微信分享时要保留核心内容，可加一句“同时检查中心方卡”。
4. **重排。** “保留 S03 这张的文案和角色，改为 3:4，标题移到上方，主景放在下方。”查看实际结果，检查人脸、文字和裁切。

**S03 立体层叠纸雕** 的场景默认跟随主题。画廊中可填写「纸雕场景」，例如“海浪托起一座灯塔”或“微缩窗景书房”。也可以直接在指令中描述场景。

画廊静态样图展示风格。下拉展开的简易排版稿只示意文字位置和方形裁切。实际成片由所选生图模型制作，细节和文字准确度取决于模型，请在发布前检查。

## 命令行工具

推荐 Python 3.9 或更高版本。在解压目录里运行。取色、网络生图后的处理和本地裁切需 Pillow，可用 python3 -m pip install Pillow 安装。

```sh
python3 scripts/generate_image.py --doctor
python3 scripts/generate_image.py --init --ref "我的角色.png" --creator-name "我的笔名"
python3 scripts/generate_image.py --prompt-only --style S03 --starter-ip geek-boy --prompt "周末读书" --safe
python3 scripts/generate_image.py --style S02 --no-ip --prompt "写作日记" --ar 3:4
python3 scripts/generate_image.py --crop "横图.png" --output "完成稿.png" --ar 2.35:1
python3 -B tests/check.py
```

- 绑定将图片复制到个人主目录的 .ip-cover-studio-reader，指定 --project 改存当前目录并优先读取。旧图片不会自动删除。想解绑可自行移走该配置目录。请勿分享个人配置。--ref 可重复传给单次生成，--starter-ip 可用 geek-boy 或 creator-girl。--no-ip 忽略档案。切换旧版本后要重新绑定。
- 默认离线。--crop-focus 从 0 到 1 指定裁切起点方向至末端的焦点，默认居中。输出旁保留原图，公众号图另存方形预览，使用 --no-wechat-square 可关闭。输出文件不能重名。
- **可选付费接口。** 仅在已设置可信服务的环境变量时使用。显式追加 --generate --provider OPENAI、GEMINI 或 ARK 会将提示词与选中的图片（包括默认绑定图）发送到对应服务。各自需要同名前缀的 _API_KEY 和 _IMAGE_MODEL 环境变量。可选 _BASE_URL 含版本路径，Ark 必填且必须支持 OpenAI Images 兼容的 b64_json 格式。Gemini 需要支持 generateContent 的图像模型。不要将密钥写入项目或发给他人。不同模型支持的尺寸、参考图数量及收费不同。无自动跨服务重试。
- 自检不检查余额。接口分支通过模拟响应测试，尚未进行真实付费调用或 WorkBuddy 端到端测试。遇到失败先核对服务返回的状态、权限和模型支持情况。

## 授权和来源

程序、文档与配方由 AI 辅助编写，按 [MIT](LICENSE) 许可。26 幅样图和两张体验角色图由 AI 为本版生成，适用范围见 [素材许可](LICENSE-ASSETS)。用户图片和生图服务输出需另行确认权利及发布要求。项目与所提及的平台无官方合作关系。
