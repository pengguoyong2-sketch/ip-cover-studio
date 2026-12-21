"""IP Cover Studio. Offline by default. Pass --generate for a network request."""
import argparse, base64, io, json, os, re, secrets, shutil, sys
from fractions import Fraction
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from urllib.parse import urlsplit

try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parents[1]
BOOK = ".ip-cover-studio-reader"
RATIOS = ("2.35:1", "3:4", "16:9", "9:16", "1:1", "5:2", "2:1", "4:5")
START = ("geek-boy", "creator-girl")
env = os.getenv

def recipes():
    html = (ROOT / "gallery.html").read_text(encoding="utf8")
    return json.loads(html.split('id="recipes">', 1)[1].split('</script>', 1)[0])

def kind(p):
    with p.open("rb") as f:
        head = f.read(12)
    for prefix, fmt in [(b"\x89PNG\r\n\x1a\n","png"),(b"\xff\xd8\xff","jpeg")]:
        if head.startswith(prefix):
            return fmt
    if head.startswith(b"RIFF") and head[8:] == b"WEBP":
        return "webp"
    raise ValueError("参考图需要 PNG、JPEG 或 WebP")

def bind(p, name, project):
    folder = (Path.cwd() if project else Path.home()) / BOOK
    ext = kind(p)
    record = dict(name=name, image=secrets.token_hex(8)+"."+ext)
    if Image:
        with Image.open(p) as im:
            rgb = im.convert("RGB")
            rgb.thumbnail((160,160))
            chips = rgb.quantize(colors=12).convert("RGB").getcolors()
            record["colors"] = ["#%02x%02x%02x"%v for count,v in sorted(chips,reverse=True)
                                if min(v)<228 and max(v)>35][:4]
    folder.mkdir(mode=0o700,exist_ok=True)
    shutil.copyfile(p, folder/record["image"])
    tmp = folder/(record["image"]+".json")
    tmp.write_text(json.dumps(record,ensure_ascii=False),encoding="utf8")
    tmp.replace(folder/"profile.json")
    return record

def lookup():
    for d in (Path.cwd(),Path.home()):
        f = d / BOOK / "profile.json"
        if f.exists():
            obj = json.loads(f.read_text(encoding="utf8"))
            pic = (f.parent / obj["image"]).resolve()
            if pic.parent != f.parent.resolve() or not pic.is_file():
                raise ValueError("档案图片异常，请重新绑定")
            return pic,obj.get("colors",[])
    return None,[]

def save(data, dst, ar, focus, square):
    if not Image:
        raise ValueError("导出需安装 Pillow")
    n,d = ar.split(":")
    ratio = Fraction(n)/Fraction(d)
    with Image.open(io.BytesIO(data)) as raw:
        ext = raw.format.lower()
        rgba = ImageOps.exif_transpose(raw).convert("RGBA")
    bg = Image.new("RGB",rgba.size,"white")
    bg.paste(rgba,mask=rgba.getchannel("A"))
    u,v = ratio.numerator,ratio.denominator
    scale = min(bg.width//u,bg.height//v)
    if scale<1:
        raise ValueError("图片太小")
    final = ImageOps.fit(bg,(scale*u,scale*v),centering=(focus,focus))
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.suffix.lower()!=".png":
        raise ValueError("输出请使用 .png")
    side = dst.with_name(dst.stem+"-wechat-1x1.png")
    if dst.exists() or (square and ar=="2.35:1" and side.exists()):
        raise ValueError("文件已存在，请指定新文件名")
    orig = dst.with_name(dst.stem+"-original-"+secrets.token_hex(4)+"."+ext)
    orig.write_bytes(data)
    final.save(dst)
    if square and ar=="2.35:1":
        ImageOps.fit(final,(final.height,)*2).save(side)
    print("已保存",dst,"原图",orig)

class Direct(HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):
        return None

def exchange(url,headers,body):
    if urlsplit(url).scheme != "https":
        raise ValueError("仅支持 HTTPS")
    with build_opener(Direct).open(Request(url,data=body,headers=headers),timeout=180) as r:
        return json.load(r)

def render(provider,text,refs,ar):
    key = env(provider+"_API_KEY") or (env("GOOGLE_API_KEY") if provider=="GEMINI" else None)
    model = env(provider+"_IMAGE_MODEL")
    if not model or not key or not re.fullmatch(r"[A-Za-z0-9_.-]+",model):
        raise ValueError("请先设置对应 API_KEY 与 IMAGE_MODEL")
    headers = {"Content-Type":"application/json"}
    if provider=="GEMINI":
        base = env("GEMINI_BASE_URL","https://generativelanguage.googleapis.com/v1beta")
        url = base.rstrip("/")+"/models/"+model+":generateContent"
        headers["x-goog-api-key"] = key
        parts = [{"text":text}]
        for p in refs:
            parts.append({"inlineData":{"mimeType":"image/"+kind(p),"data":base64.b64encode(p.read_bytes()).decode()}})
        data = {"contents":[{"parts":parts}],"generationConfig":{"responseModalities":["TEXT","IMAGE"]}}
        obj = exchange(url,headers,json.dumps(data).encode())
        for elem in obj["candidates"][0]["content"]["parts"]:
            if "inlineData" in elem:
                return base64.b64decode(elem["inlineData"]["data"])
        raise ValueError("未返回图像")
    base = env(provider+"_BASE_URL","https://api.openai.com/v1" if provider=="OPENAI" else "")
    headers["Authorization"] = "Bearer "+key
    data = {"model":model,"prompt":text,"size":"1024x1024" if ar=="1:1" else
            ("1024x1536" if ar in ("3:4","9:16","4:5") else "1536x1024")}
    if refs:
        url = base.rstrip("/")+"/images/edits"
        mark = secrets.token_hex(20)
        headers["Content-Type"]="multipart/form-data; boundary="+mark
        pieces = []
        for k,val in data.items():
            pieces.append(f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{val}\r\n'.encode())
        for i,p in enumerate(refs):
            t = kind(p)
            pieces += [f'--{mark}\r\nContent-Disposition: form-data; name="image[]"; filename="ref{i}.{t}"\r\nContent-Type: image/{t}\r\n\r\n'.encode(),p.read_bytes(),b'\r\n']
        body = b''.join(pieces)+f'--{mark}--\r\n'.encode()
    else:
        url = base.rstrip("/")+"/images/generations"
        body = json.dumps(data).encode()
    return base64.b64decode(exchange(url,headers,body)["data"][0]["b64_json"])

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group()
    for k in ("doctor","init","prompt-only","generate"):
        mode.add_argument("--"+k,action="store_true")
    mode.add_argument("--crop",type=Path)
    src=ap.add_mutually_exclusive_group()
    src.add_argument("--ref",type=Path,action="append")
    src.add_argument("--no-ip",action="store_true")
    src.add_argument("--starter-ip",choices=START)
    ap.add_argument("--creator-name",default="创作者")
    ap.add_argument("--project",action="store_true")
    ap.add_argument("--ar",choices=RATIOS,default=RATIOS[0])
    ap.add_argument("--output",type=Path,default=Path("output/cover.png"))
    ap.add_argument("--crop-focus",type=float,default=.5)
    ap.add_argument("--no-wechat-square",action="store_true")
    ap.add_argument("--safe",action="store_true")
    ap.add_argument("--style",choices=["S%02d"%i for i in range(1,27)])
    ap.add_argument("--provider",choices=["OPENAI","GEMINI","ARK"])
    msg=ap.add_mutually_exclusive_group()
    msg.add_argument("--prompt",default="")
    msg.add_argument("--prompt-file",type=Path)
    a=ap.parse_args()
    if not 0<=a.crop_focus<=1:
        ap.error("焦点范围 0 到 1")
    if a.doctor:
        print("方向",len(recipes()),"Pillow",bool(Image),"已绑定",bool(lookup()[0]))
        for n in START:
            print(n,kind(ROOT/"assets"/(n+".png")))
        for p in ("OPENAI","GEMINI","ARK"):
            print(p,"密钥已设置",bool(env(p+"_API_KEY") or p=="GEMINI" and env("GOOGLE_API_KEY")),"模型已设置",bool(env(p+"_IMAGE_MODEL")))
        return
    if a.init:
        if len(a.ref or [])!=1:
            ap.error("绑定需要一张 --ref")
        print(bind(a.ref[0],a.creator_name,a.project))
        return
    if a.crop:
        return save(a.crop.read_bytes(),a.output,a.ar,a.crop_focus,not a.no_wechat_square)
    refs=a.ref or []
    colors=[]
    if a.starter_ip:
        refs=[ROOT/"assets"/(a.starter_ip+".png")]
    elif not refs and not a.no_ip:
        pic,colors=lookup()
        if pic:
            refs=[pic]
    for f in refs:
        kind(f)
    text=a.prompt_file.read_text(encoding="utf8") if a.prompt_file else a.prompt
    if not text.strip():
        ap.error("请提供主题或完整提示词")
    if a.style:
        name,scene,bg,accent,person,obj=recipes()[int(a.style[1:])-1]
        text+="。"+name+"。"+scene+(person if refs else obj)+"。主色 #"+bg+" 点缀 #"+accent
    text+="。"+("按参考图保持人物身份，统一光影材质。" if refs else "不出现人物。")
    if colors:
        text+="可参考配色 "+" ".join(colors)
    text+="。目标画幅 "+a.ar+(" 上方标题，下方主物，留底边。" if a.ar in ("9:16","3:4","4:5") else " 保留完整标题，边缘留白。")
    if a.safe and a.ar=="2.35:1":
        text+="核心内容集中于画面正中40%宽度。"
    print(text,"参考图数量",len(refs))
    if a.generate:
        if not Image or not a.provider or a.output.exists() or a.output.suffix.lower()!=".png" or (a.ar=="2.35:1" and not a.no_wechat_square and a.output.with_name(a.output.stem+"-wechat-1x1.png").exists()):
            ap.error("请检查 Pillow、--provider 和输出 PNG 是否重名")
        data=render(a.provider,text,refs,a.ar)
        save(data,a.output,a.ar,a.crop_focus,not a.no_wechat_square)

if __name__=="__main__":
    try:
        main()
    except HTTPError as e:
        sys.exit("服务返回 HTTP "+str(e.code)+"，请检查模型及权限。")
    except (KeyError,IndexError,ValueError,OSError,TypeError) as e:
        sys.exit("执行失败，请检查本地文件、参数及接口响应格式。"+type(e).__name__)
