import base64, os, tempfile, sys, unittest, io, contextlib
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import generate_image as g

class Check(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        orig=Path.cwd()
        self.addCleanup(os.chdir,orig)
        os.chdir(t.name)
        p=patch.dict(os.environ,dict(HOME=t.name,OPENAI_API_KEY="test",GEMINI_API_KEY="test",ARK_API_KEY="test",OPENAI_IMAGE_MODEL="example",GEMINI_IMAGE_MODEL="example",ARK_IMAGE_MODEL="example",ARK_BASE_URL="https://example.org/v1"),clear=True)
        p.start()
        self.addCleanup(p.stop)
        self.img=g.ROOT/"assets/geek-boy.png"
    def call(self,*args):
        with patch.object(sys,"argv",["tool",*map(str,args)]),contextlib.redirect_stdout(io.StringIO()) as stream:
            g.main()
            return stream.getvalue()
    def test_diagnostics(self):
        self.assertIn("26",self.call("--doctor"))
    def test_binding(self):
        self.call("--init","--ref",self.img)
        self.assertTrue(g.lookup()[1])
        self.assertIn("数量 1",self.call("--prompt","文字"))
        self.assertIn("数量 0",self.call("--no-ip","--prompt","文字"))
    def test_project(self):
        self.call("--init","--ref",self.img)
        Path("other").mkdir()
        os.chdir("other")
        self.call("--init","--project","--ref",g.ROOT/"assets/creator-girl.png")
        self.assertEqual(g.lookup()[0].read_bytes(),(g.ROOT/"assets/creator-girl.png").read_bytes())
        g.lookup()[0].unlink()
        with self.assertRaises(ValueError):g.lookup()
    def test_recipes(self):
        with patch.object(g,'exchange') as m:
            for i,r in enumerate(g.recipes(),1):
                for ar in g.RATIOS:
                    s=self.call("--style","S%02d"%i,"--ar",ar,"--prompt","练习","--prompt-only","--starter-ip","geek-boy")
                    self.assertIn(r[4],s)
                    self.assertIn(ar,s)
            m.assert_not_called()
    def test_paper_scene(self):
        for opts in [("--no-ip",),("--starter-ip","creator-girl")]:
            result=self.call("--style","S03","--prompt","山海间的灯塔",*opts)
            for word in ("立体层叠纸雕","山海间的灯塔","纸边","投影"):
                self.assertIn(word,result)
            for word in ("拱门","拱洞","书房","书桌","窗景"):
                self.assertNotIn(word,result)
        self.assertIn("拱门书房",self.call("--style","S03","--prompt","拱门书房"))
    def test_square(self):
        self.call("--crop",self.img,"--output","a.png")
        for f in ("a.png","a-wechat-1x1.png"):
            with g.Image.open(f) as im:
                self.assertAlmostEqual(im.width/im.height,1 if "1x1" in f else 2.35)
        self.assertEqual(next(Path().glob("a-original*")).read_bytes(),self.img.read_bytes())
        with self.assertRaises(ValueError):self.call("--crop",self.img,"--output","a.png")
    def test_channels(self):
        payload=base64.b64encode(b"test").decode()
        for provider in ["OPENAI","ARK","GEMINI"]:
            for refs in [[],[self.img,self.img]]:
                with patch.object(g,"exchange",return_value={"data":[{"b64_json":payload}],"candidates":[{"content":{"parts":[{"inlineData":{"data":payload}}]}}]}) as ex:
                    self.assertEqual(g.render(provider,"文章",refs,"3:4"),b"test")
                    url,h,body=ex.call_args.args
                    if provider=="GEMINI": self.assertEqual(body.count(b"inlineData"),len(refs))
                    else:
                        self.assertTrue(url.endswith("/edits" if refs else "/generations"))
                        self.assertEqual(body.count(b'image[]'),len(refs))
    def test_failure(self):
        with patch.object(g,'exchange',side_effect=OSError) as m:
            with self.assertRaises(OSError):g.render("OPENAI","文章",[self.img],"1:1")
            self.assertEqual(m.call_count,1)
    def test_transparency(self):
        g.Image.new("RGBA",(120,160),(0,0,0,0)).save("alpha.png")
        self.call("--crop","alpha.png","--output","out.png","--ar","3:4")
        with g.Image.open("out.png") as im:self.assertEqual(im.getpixel((1,1)),(255,255,255))
unittest.main()
