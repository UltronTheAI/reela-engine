from pathlib import Path

from PIL import Image

from reela.assets import AssetStore
from reela.blueprint import _caption_groups, build_blueprint
from reela.config import RenderConfig
from reela.schemas import VoiceDocument
from reela.typography import Typography

ROOT = Path(__file__).parents[1]


def test_phrase_groups_preserve_text_and_keep_named_expressions_together():
    text = "In 2019, he moved into a new house with an old Windows 7 computer."
    groups = _caption_groups(text, [])
    tokens = text.split()
    pieces = [" ".join(tokens[a:b]) for a, b in groups]
    assert " ".join(pieces) == text
    assert all(1 <= b-a <= 7 for a, b in groups)
    assert any("Windows 7" in piece for piece in pieces)


def test_blueprint_keeps_phrase_visible_through_next_visual_boundary():
    doc = VoiceDocument.model_validate({"captions": [
        {"text": "In 2019, he moved into a new house with an old Windows 7 computer."},
        {"text": "Then Java made the calculator work."},
    ]})
    timings = {0: {"start": 0, "end": 2.2}, 1: {"start": 3.0, "end": 4.7}}
    words = {0: [(i*.25, i*.25+.18) for i in range(13)],
             1: [(3+i*.25, 3+i*.25+.18) for i in range(6)]}
    bp = build_blueprint(doc, AssetStore(ROOT), 21, 5, RenderConfig.from_root(ROOT),
                         aligned_words=words, sentence_timings=timings,
                         alignment_mode="forced-whisper-sequence")
    first = bp["scenes"][0]
    assert len(first["captions"]) > 1
    assert first["captions"][-1]["end_frame"] == first["end_frame"]
    assert first["captions"][-1]["end_frame"] > first["captions"][-1]["speech_end_frame"]
    assert first["captions"][0]["box"][2] >= 780
    for left, right in zip(first["captions"], first["captions"][1:]):
        assert left["hold_end_frame"] == right["start_frame"]
        assert left["visible_end_frame"] >= right["start_frame"]
        assert left["hold_end_frame"] >= left["reveal_completion_frame"]


def test_minimum_font_sizes_scale_for_preview_and_cannot_shrink_below_minimum():
    typo = Typography(ROOT)
    style = typo.styles["serif-classic"]
    normal = {"text": "Story", "style": "serif-classic"}
    assert typo.effective_size(normal, style, scale=.4) >= 80
    assert typo.effective_size(normal, style, output_scale=2/3) == 53
    emphasized = {"text": "Swaraj", "style": "handwritten-blue", "emphasis": True}
    assert typo.effective_size(emphasized, typo.styles["handwritten-blue"], scale=.5) >= 55


def test_caption_exit_is_applied_to_actual_compositor_pixels():
    from reela.compositor import Compositor

    store = AssetStore(ROOT)
    bg = store.paths("background")[0]
    scene = {"id": "caption-fade", "background": {"asset": bg.relative_to(ROOT).as_posix()},
             "start_frame": 0, "end_frame": 30, "characters": [], "stickers": [], "memes": [],
             "captions": [{"id": "c", "text": "Visible words", "style": "serif-classic",
                 "box": [70, 250, 850, 500], "start_frame": 0, "end_frame": 30,
                 "exit_start_frame": 20, "exit_duration_frames": 10,
                 "words": [{"text": "Visible", "style": "serif-classic", "start_frame": 0},
                           {"text": "words", "style": "serif-classic", "start_frame": 2}]}]}
    comp = Compositor((540, 960)); typo = Typography(ROOT)
    def assets(path, size=None):
        return store.image(ROOT / path, size)
    early = comp.render_scene(scene, 12, assets, typo, (1080, 1920))
    late = comp.render_scene(scene, 25, assets, typo, (1080, 1920))
    assert early.tobytes() != late.tobytes()
    assert ImageChops_difference(early.convert('RGB'), late.convert('RGB')).getbbox() is not None


def test_revealed_caption_persists_after_speech_ends_in_production_compositor():
    from reela.compositor import Compositor
    store=AssetStore(ROOT); bg=store.paths('background')[0]; typo=Typography(ROOT)
    scene={'id':'persistent-caption','background':{'asset':bg.relative_to(ROOT).as_posix()},
        'start_frame':0,'end_frame':90,'characters':[],'stickers':[],'memes':[],
        'captions':[{'id':'persistent','text':'Curiosity took over.','style':'serif-classic',
            'box':[70,160,850,490],'start_frame':0,'end_frame':24,
            'speech_start_frame':0,'speech_end_frame':24,
            'words':[{'text':'Curiosity','style':'serif-classic','start_frame':0,'end_frame':8},
                     {'text':'took','style':'serif-classic','start_frame':8,'end_frame':15},
                     {'text':'over.','style':'serif-classic','start_frame':15,'end_frame':24}]}]}
    comp=Compositor((540,960))
    def loader(path,size=None): return store.image(ROOT/path if not Path(path).is_absolute() else path,size)
    at_speech_end=comp.render_scene(scene,23,loader,typo,(1080,1920))
    during_pause=comp.render_scene(scene,60,loader,typo,(1080,1920))
    assert ImageChops_difference(at_speech_end.convert('RGB'),during_pause.convert('RGB')).getbbox() is None
    prepared=comp._prepared['persistent-caption']['captions'][0]
    assert prepared['visible_end_frame']==90
    assert prepared['speech_end_frame']==24
    assert prepared['hold_end_frame']>=60


def test_planner_serializes_separate_speech_and_visual_lifecycle():
    doc=VoiceDocument.model_validate({'captions':[{'text':'This is Swaraj.'},
        {'text':'Curiosity took over.'}]})
    bp=build_blueprint(doc,AssetStore(ROOT),11,6,RenderConfig.from_root(ROOT),
        sentence_timings={0:{'start':0,'end':1.0},1:{'start':2.4,'end':3.0}},
        aligned_words={0:[(0,.2),(.22,.4),(.42,.9)],1:[(2.4,2.65),(2.66,2.8),(2.81,3.0)]},
        alignment_mode='diagnostic')
    first=bp['scenes'][0]['captions'][0]
    assert first['speech_end_frame']==27
    assert first['visible_end_frame']>=72
    assert first['hold_end_frame']==first['visible_end_frame']
    assert first['hold_end_frame']>=first['reveal_complete_frame']
    assert first['entrance_duration_frames']>0
    assert first['exit_duration_frames']>=0


def test_character_is_resolved_below_caption_band_with_clearance():
    from reela.layout import LayoutEngine
    scene={'id':'head-exclusion','start_frame':0,'end_frame':90,
        'captions':[{'id':'caption','text':'This is Swaraj.','style':'serif-classic','box':[70,160,850,490],
            'start_frame':0,'end_frame':90,'words':[{'text':w,'style':'serif-classic','start_frame':0} for w in ('This','is','Swaraj.')]}],
        'characters':[{'id':'hero','asset':'actor.png','x':540,'y':1320,'height':1080,'start_frame':0,'end_frame':90,
                       'animation':{'type':'slide-up','duration_frames':14},'idle_animation':'breathing'}],
        'stickers':[],'memes':[]}
    actor=Image.new('RGBA',(500,900),(70,90,110,255))
    solved,report=LayoutEngine((1080,1920)).solve(scene,lambda *_:actor,Typography(ROOT))
    caption=next(x for x in report['elements'] if x['kind']=='caption')
    character=next(x for x in report['elements'] if x['kind']=='character')
    assert caption['visible_rect'][1]+caption['visible_rect'][3]+48 <= character['visible_rect'][1]
    assert character['visible_rect'][1]>=750
    assert not report['remaining_violations']


def test_long_mixed_style_phrase_reflows_by_measured_fit_without_small_type():
    from reela.layout import LayoutEngine
    text='game development using Unreal Engine 4,'
    styles=[('game','handwritten-blue',True),('development','handwritten-blue',True),
            ('using','serif-classic',False),('Unreal','serif-bold',True),
            ('Engine','serif-bold',True),('4,','serif-bold',True)]
    words=[{'text':word,'style':style,'emphasis':emphasis,'size_factor':1.5 if emphasis else 1.0,
            'start_frame':index*12,'end_frame':index*12+10} for index,(word,style,emphasis) in enumerate(styles)]
    scene={'id':'mixed-overflow','start_frame':0,'end_frame':120,'captions':[{
        'id':'wide-but-too-tall','text':text,'style':'serif-classic','box':[70,160,850,490],
        'start_frame':0,'end_frame':120,'words':words}],
        'characters':[],'stickers':[],'memes':[]}
    solved,report=LayoutEngine((1080,1920)).solve(scene,lambda *_:Image.new('RGBA',(10,10),(0,0,0,0)),Typography(ROOT))
    assert len(solved['captions'])==2
    assert [word['text'] for caption in solved['captions'] for word in caption['words']]==[x[0] for x in styles]
    typo=Typography(ROOT)
    assert all(typo.effective_size(word,typo.styles.get(word['style'],typo.styles['serif-classic']))>=110
               for caption in solved['captions'] for word in caption['words'] if word['emphasis'])
    for caption in solved['captions']:
        typo.draw_rich(Image.new('RGBA',(1080,1920),'white'),caption['words'],box=caption['box'],frame=99)
    assert all(caption['box'][2]>=780 for caption in solved['captions'])
    assert not report['remaining_violations']


def test_phrase_replacement_changes_pixels_smoothly_without_resetting_old_words():
    from reela.compositor import Compositor
    store=AssetStore(ROOT); bg=store.paths('background')[0]; typo=Typography(ROOT)
    scene={'id':'replace','background':{'asset':bg.relative_to(ROOT).as_posix()},'start_frame':0,'end_frame':60,
      'characters':[],'stickers':[],'memes':[],'captions':[
       {'id':'a','text':'This is','style':'serif-classic','box':[70,160,850,490],'start_frame':0,'end_frame':30,
        'visible_start_frame':0,'visible_end_frame':30,'words':[{'text':'This','style':'serif-classic','start_frame':0}, {'text':'is','style':'serif-classic','start_frame':4}]},
       {'id':'b','text':'Swaraj!','style':'serif-classic','box':[70,160,850,490],'start_frame':30,'end_frame':60,
        'visible_start_frame':30,'visible_end_frame':60,'replacement_from':'a','replacement_duration_frames':8,
        'words':[{'text':'Swaraj!','style':'handwritten-blue','start_frame':30,'emphasis':True}]}]}
    comp=Compositor((540,960))
    def loader(path,size=None): return store.image(ROOT/path if not Path(path).is_absolute() else path,size)
    frames=[comp.render_scene(scene,index,loader,typo,(1080,1920)).convert('RGB') for index in (29,30,31,32,33,34,37)]
    diffs=[ImageChops_difference(a,b).getbbox() for a,b in zip(frames,frames[1:])]
    assert all(diff is not None for diff in diffs[:4])


def test_legacy_long_caption_reflows_before_layout_collision_checks():
    from reela.layout import LayoutEngine

    text = "He learned programming and built useful tools with Python Java databases and web development."
    tokens = text.split()
    words = [{"text": token, "style": "serif-classic", "start_frame": i*3,
              "end_frame": i*3+2} for i, token in enumerate(tokens)]
    actor = Image.new("RGBA", (260, 500), (40, 70, 100, 255))
    scene = {"id": "legacy-long-caption", "start_frame": 0, "end_frame": 90,
             "captions": [{"id": "legacy-caption", "text": text, "style": "serif-classic",
                           "box": [560, 80, 360, 560], "start_frame": 0,
                           "end_frame": 90, "words": words}],
             "characters": [{"id": "actor", "asset": "fixture.png", "x": 540,
                             "y": 1300, "height": 700, "start_frame": 0,
                             "end_frame": 90}], "stickers": [], "memes": []}
    solved, report = LayoutEngine((1080, 1920)).solve(scene, lambda *_: actor, Typography(ROOT))
    assert len(solved["captions"]) > 1
    assert all(caption["box"][2] >= 760 for caption in solved["captions"])
    assert not report["remaining_violations"]


def ImageChops_difference(a, b):
    from PIL import ImageChops
    return ImageChops.difference(a, b)
