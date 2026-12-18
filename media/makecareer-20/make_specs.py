"""Writes specs/MC_NN_<題名>.json for the 20 MakeCareer shorts (the scripts are the approved ones, unchanged in
meaning; '|' only marks where a subtitle is split, `say` only changes how a number is read).

Edit the SCENES below and run `python3 make_specs.py`, then `bash build.sh specs/MC_NN_*.json`.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = {"engine": "voicevox", "voice": 11, "speed": 1.1, "intonation": 1.15, "hook_intonation": 1.3}   # 玄野武宏 ノーマル (VOICEVOX CORE 0.17.1, VVM 4.vvm)


def L(text, say=None):
    return {"text": text, "say": say} if say else text


def cta(telop, line, bg):
    return {"type": "cta", "kind": "line", "telop": telop, "bg": bg, "lines": [line]}


V = {}

V["01"] = dict(title="「昇給あり」の、その先", short="昇給ありの先", topic="20代の転職", bgm="bright",
               format="求人票の読み解き：「昇給あり」を評価の中身に分解", scenes=[
    {"type": "hook", "headline": "転職先の{「昇給あり」}、\n安心？", "bg": "p3_phone",
     "card": {"head": "求人の例", "text": "{昇給あり}", "size": 84, "w": 560},
     "lines": ["転職先の「昇給あり」、安心？"]},
    {"type": "flow", "telop": "{上がる仕組み}まで確認", "bg": "p4_desk",
     "rows": [{"nodes": ["昇給\nあり", "上がる\n仕組み"], "arrows": ["その先"], "at": 0.5}],
     "lines": ["今の給料を変えたいなら、|上がる仕組みまで確認。"]},
    {"type": "cards", "telop": "何が{評価}される？", "bg": "p6_office",
     "cards": [{"title": "売上", "at": 0.05}, {"title": "担当できる仕事", "at": 0.35}, {"title": "役職", "at": 0.75}],
     "lines": ["売上、担当できる仕事、役職。", "何が評価されるのかで、|目指す働き方は変わります。"]},
    {"type": "quote", "telop": "面接で{聞く}なら", "bg": "c_interview", "head": "質問の例",
     "quote": ["「どんな仕事ができると、", "{給与の見直し}に", "つながりますか」"], "stamp": "判断材料は入社後の道筋", "stamp_at": 1,
     "lines": ["「どんな仕事ができると、|給与の見直しにつながりますか」。", "判断材料は、|入社後の道筋です。"]},
    cta("{仕事選び}から相談したい人は", "仕事選びから相談したい人は、|プロフィールのLINEから無料相談へ。", "p5_home")])

V["02"] = dict(title="未経験だから、給料は我慢？", short="未経験と給料", topic="接客・販売から転職", bgm="calm",
               format="経験の変換：販売の場面を営業の応募で使える行動へ対応づけ", scenes=[
    {"type": "hook", "center": True, "headline": "未経験だから、\n{給料は我慢？}", "bg": "p7_suggest",
     "lines": ["未経験だから、給料は我慢？"]},
    {"type": "compare", "telop": "{職種}は初めてでも", "bg": "p5_serve",
     "left": {"head": "職種", "label": "営業は", "value": "初めて", "color": "grey"},
     "right": {"head": "経験", "label": "販売で", "value": "ある", "at": 0.5},
     "lines": ["職種が初めてでも、|今までの経験までゼロにはなりません。"]},
    {"type": "flow", "telop": "販売の経験を{営業の応募}へ", "bg": [["p7_suggest", 0], ["p4_meeting", 1]],
     "rows": [{"head": "販売で", "nodes": ["希望を\n聞く", "商品を\n提案"], "at": 0},
              {"head": "営業の応募で", "nodes": ["どう\n活かせる？"], "at": 1}],
     "lines": ["販売で、お客さまの希望を聞いて|商品を提案していた。", "その経験を、|営業の応募でどう活かせるか。"]},
    {"type": "cards", "telop": "「初めて」と「できない」は{別}", "bg": "p3_desk", "vs": "≠",
     "cards": [{"title": "職種は初めて", "at": 0.45}, {"title": "何もできない", "at": 0.65}],
     "lines": ["年収アップは約束できなくても、|「職種は初めて」と「何もできない」は|分けて考えたい。"]},
    cta("{経験に合う}仕事選びは", "経験に合う仕事選びは、|プロフィールのLINEから無料相談へ。", "p6_office")])

V["03"] = dict(title="月給2万円アップ、通勤は？", short="月給と通勤", topic="給料で転職先を選ぶ前に", bgm="bright",
               format="生活場面＋計算：給与＋2万円と通勤＋30分を並べ、月20時間へ", scenes=[
    {"type": "hook", "center": True, "headline": "月給アップ。\n{通勤も増える？}", "bg": "p6_train",
     "lines": ["月給アップ。通勤も増える？"]},
    {"type": "compare", "telop": "{給料}と{通勤}を並べる", "tag": "説明例", "bg": "p6_train",
     "left": {"head": "給与", "label": "月給", "value": "+2万"},
     "right": {"head": "通勤", "label": "片道", "value": "+30分", "color": "orange", "at": 0.55},
     "lines": [L("例えば月給が2万円上がって、|通勤が片道30分長くなる。", "例えば月給が二万円上がって、|通勤が片道三十分長くなる。")]},
    {"type": "calc", "telop": "通勤の{追加}を計算", "tag": "説明例（月20日通う場合）", "bg": "a_train",
     "rows": [{"text": "片道 {+30分}", "at": 0}, {"text": "往復で {60分}", "at": 0.3},
              {"text": "60分 × 20日 ＝ {1,200分}", "at": 0.55}, {"text": "1か月で {+20時間}", "at": 0.85}],
     "lines": [L("月に20日通えば、|往復で20時間の追加です。", "月に二十日通えば、|往復で二十時間の追加です。"),
               "その条件が合うかは、人それぞれ。"]},
    {"type": "cards", "telop": "{帰宅する時刻}まで並べる", "bg": "a_home", "vs": "＋",
     "cards": [{"title": "給料", "sub": "月給 +2万円", "at": 0.1}, {"title": "帰宅する時刻", "sub": "通勤 片道+30分", "at": 0.4}],
     "lines": ["給料だけでなく、|帰宅する時刻まで並べると|判断しやすくなります。"]},
    cta("{生活に合う}仕事選びは", "自分の生活に合う仕事選びは、|プロフィールのLINEから無料相談へ。", "p5_street")])

V["04"] = dict(title="高収入求人の、固定給と歩合", short="固定給と歩合", topic="未経験・高収入の求人", bgm="drive",
               format="仕組みの分解：固定給と歩合を別部品にし、達成した月・できない月を問う", scenes=[
    {"type": "hook", "center": True, "headline": "その高収入、\n{毎月入る？}", "bg": "p3_phone",
     "lines": ["その高収入、毎月入る？"]},
    {"type": "cards", "telop": "{固定給}と{歩合}を分ける", "bg": "p4_desk", "vs": "＋",
     "cards": [{"title": "固定給", "sub": "毎月の給与", "at": 0.6}, {"title": "歩合", "sub": "条件達成で上乗せ", "at": 0.8}],
     "lines": ["未経験から稼げる求人を見つけたら、|固定給と歩合を分けて確認。"]},
    {"type": "steps", "telop": "求人で{確かめる}こと", "bg": "p6_office",
     "items": [{"text": "何を{達成}すると？", "at": 0}, {"text": "{いくら}上乗せされる？", "at": 0.5},
               {"text": "達成できない月は{いくら}？", "at": 1}],
     "lines": ["何を達成すると、|いくら上乗せされるのか。", "達成できない月は、|いくらになるのか。"]},
    {"type": "cards", "telop": "{両方}大事", "bg": "c_budget", "vs": "＆",
     "cards": [{"title": "稼げる可能性", "at": 0.1}, {"title": "毎月の生活費", "sub": "を払える条件", "at": 0.45}],
     "lines": ["大きく稼げる可能性と、|毎月の生活費を払える条件は、|両方大事です。"]},
    cta("{収入の条件}から選ぶなら", "収入の条件から仕事を選びたい人は、|プロフィールのLINEから無料相談へ。", "p6_home")])

V["05"] = dict(title="転職理由が「給料」なら", short="転職理由が給料", topic="面接の答え方", bgm="calm",
               format="面接回答の言い換え：本音＋次にしたい仕事で回答を組み立てる", scenes=[
    {"type": "hook", "center": True, "headline": "転職理由が給料。\n{言っていい？}", "bg": "c_interview",
     "lines": ["転職理由が給料。言っていい？"]},
    {"type": "flow", "telop": "本音は{大切な理由}", "bg": "p3_desk",
     "rows": [{"nodes": ["生活を\n変えたい", "次に\nしたいこと"], "arrows": ["セットに"], "at": 1}],
     "lines": ["生活を変えたいのは、|大切な理由です。", "面接では、|次に何をしたいかもセットに。"]},
    {"type": "build", "telop": "例えば、こう{組み立てる}", "head": "回答の例", "bg": "p7_suggest",
     "pieces": [{"text": "販売で培った{提案力}を、", "tag": "経験", "at": 0.15},
                {"text": "{営業}でも活かしたい。", "tag": "したい仕事", "at": 0.6},
                {"text": "任される仕事を広げて、", "tag": "広げる", "at": 1.0},
                {"text": "{収入}も伸ばしたい。", "tag": "収入", "at": 1.55}],
     "lines": ["例えば、「販売で培った提案力を、|営業でも活かしたい。", "任される仕事を広げて、|収入も伸ばしたい」。"]},
    {"type": "flow", "telop": "{経験}と{やりたい仕事}をつなぐ", "bg": "p4_meeting",
     "rows": [{"nodes": ["自分の\n本当の経験", "応募先で\nやりたい仕事"], "arrows": ["つなげる"], "at": 0}],
     "lines": ["自分の本当の経験と、|応募先でやりたい仕事をつなげる。"]},
    cta("{伝え方}を相談したい人は", "伝え方を相談したい人は、|プロフィールのLINEから。", "p5_home")])

V["06"] = dict(title="ITの仕事は、コードだけ？", short="ITはコードだけ", topic="ITに興味がある人へ", bgm="bright",
               format="仕事内容の疑似体験：問い合わせ→確認→説明の流れを順に見せる", scenes=[
    {"type": "hook", "center": True, "headline": "IT転職、\n{全員がコードを書く？}", "bg": "p1_pc",
     "lines": ["IT転職、全員がコードを書く？"]},
    {"type": "cards", "telop": "{ITサポート}の仕事", "bg": "c_headset",
     "cards": [{"title": "使い方の案内", "at": 0.35}, {"title": "問い合わせ対応", "at": 0.55},
               {"title": "システムの設定", "at": 0.8}],
     "lines": ["ITサポートには、|使い方の案内、問い合わせ対応、|システムの設定などを担う仕事もあります。"]},
    {"type": "flow", "telop": "相手の{困り事}から", "bg": "p1_support",
     "rows": [{"nodes": ["困り事を\n聞く", "状況を\n確認", "手順を\n説明"], "at": 0}],
     "lines": ["相手の困り事を聞いて、|手順を説明する。", "そんな仕事の選択肢も|あるんです。"]},
    {"type": "quote", "telop": "{求人ごと}に確認", "bg": "p6_office", "head": "応募前に見るところ",
     "quote": ["必要な{パソコン操作}", "必要な{経験}"],
     "lines": ["ただし、必要なパソコン操作や経験は|求人ごとに確認。"]},
    cta("{狙える職種}を知りたいなら", "自分が狙える職種は、|プロフィールのLINEから無料相談へ。", "p8_book")])

V["07"] = dict(title="サポート職、電話はどれくらい？", short="サポート職と電話", topic="接客から座る仕事へ", bgm="calm",
               format="働き方の比較：電話中心と文字の対応、立ち仕事と対人対応を分ける", scenes=[
    {"type": "hook", "center": True, "headline": "接客から転職。\n{電話は平気？}", "bg": "p5_serve",
     "lines": ["接客から転職。電話は平気？"]},
    {"type": "cards", "telop": "{カスタマーサポート}とは", "bg": "c_headset",
     "cards": [{"title": "電話", "sub": "声で対応", "at": 0.55}, {"title": "チャット", "sub": "文字で対応", "at": 0.7}],
     "lines": ["カスタマーサポートは、|電話やチャットで困り事を解決する仕事。"]},
    {"type": "compare", "telop": "{窓口}で一日が変わる", "bg": "c_headset_hands",
     "left": {"head": "電話中心", "label": "声の", "value": "対応", "color": "orange", "at": 0.15},
     "right": {"head": "文字が多い", "label": "文字の", "value": "対応", "at": 0.35},
     "lines": ["ただ、電話中心か、文字の対応が多いかで、|一日の働き方は変わります。"]},
    {"type": "cards", "telop": "減らしたいのは{どっち}？", "bg": "p5_street", "vs": "／",
     "cards": [{"title": "立ち仕事", "at": 0.1}, {"title": "人とのやり取り", "at": 0.5}],
     "lines": ["立ち仕事を減らしたいのか、|人とのやり取りを減らしたいのか。", "窓口の種類まで見ると、|選びやすくなります。"]},
    cta("{経験に合う}仕事は", "経験に合う仕事は、|プロフィールのLINEから無料相談へ。", "p1_pc")])

V["08"] = dict(title="営業を、ひとまとめにしない", short="営業の出会い方", topic="販売・接客から営業へ", bgm="drive",
               format="出会い方の比較：声をかける矢印と問い合わせが入る矢印", scenes=[
    {"type": "hook", "center": True, "headline": "営業って、\n{全部飛び込み？}", "bg": "b_street",
     "lines": ["営業って、全部飛び込み？"]},
    {"type": "flow", "telop": "見るのは{出会う方法}", "bg": "p7_suggest",
     "rows": [{"nodes": ["営業", "お客さま"], "arrows": ["どう出会う？"], "at": 0.5}],
     "lines": ["販売から転職するなら、|お客さまと出会う方法を見てください。"]},
    {"type": "flow", "telop": "営業の{出会い方}", "bg": "p4_meeting",
     "rows": [{"head": "新しく声をかける", "nodes": ["営業", "お客さま"], "arrows": ["声をかける"], "at": 0},
              {"head": "反響営業", "nodes": ["お客さま", "営業"], "arrows": ["問い合わせ"], "at": 0.45,
               "colors": ["orange", "teal"]}],
     "lines": ["新しく声をかける仕事もあれば、|問い合わせを受けて提案する|反響営業もあります。"]},
    {"type": "quote", "telop": "{反響営業}なら…", "bg": "p6_office", "head": "よくある思い込み",
     "quote": ["{楽}・{ノルマなし}？"], "stamp": "とは限らない", "stamp_at": 0.6,
     "lines": ["ただし、反響なら楽、|ノルマなしとは限りません。"]},
    {"type": "cards", "telop": "{両方}を確認", "bg": "p4_desk", "vs": "＋",
     "cards": [{"title": "出会い方", "at": 0.0}, {"title": "目標", "at": 0.35}],
     "lines": ["出会い方と目標の|両方を確認。"]},
    cta("{接客経験}を活かすなら", "接客経験を活かす選択肢は、|プロフィールのLINEから無料相談へ。", "p5_teach")])

V["09"] = dict(title="Webマーケの、画面の裏側", short="Webマーケの裏側", topic="SNSが好きな20代へ", bgm="bright",
               format="仕事の裏側：投稿→閲覧→申込みの流れから理由を探す", scenes=[
    {"type": "hook", "center": True, "headline": "Webマーケ、\n{毎日投稿する仕事？}", "bg": "c_calendar_phone",
     "lines": ["Webマーケ、毎日投稿する仕事？"]},
    {"type": "cards", "telop": "{画面の裏側}も見る", "bg": "p6_office", "vs": "→",
     "cards": [{"title": "投稿", "sub": "画面の表", "at": 0.2}, {"title": "裏側", "sub": "数字と理由", "at": 0.65}],
     "lines": ["SNSが好きで転職を考えるなら、|画面の裏側も見てください。"]},
    {"type": "flow", "telop": "{見られる}≠{申し込まれる}", "bg": "p4_desk", "tag": "説明用",
     "rows": [{"nodes": ["投稿", "閲覧", "申込み"], "at": 0, "colors": ["teal", "teal", "orange"]}],
     "note": "{申込み}が増えないのは？", "note_at": 0.7,
     "lines": ["例えば、投稿は見られたのに|申込みが増えない。"]},
    {"type": "steps", "telop": "{数字}から理由を探す", "bg": "p1_pc",
     "items": [{"text": "理由を{数字}から探す", "at": 0}, {"text": "{誰に何を}伝えるか考え直す", "at": 0.5}],
     "lines": ["その理由を数字から探して、|誰に何を伝えるかを考え直す。"]},
    {"type": "cards", "telop": "{予算管理}や{分析}も", "bg": "p6_office",
     "cards": [{"title": "広告の予算管理", "at": 0.1}, {"title": "分析", "at": 0.35}],
     "lines": ["広告の予算管理や分析も、|仕事の一部です。", "結果の理由を考えることに、|興味はありますか。"]},
    cta("{職種選び}の相談は", "職種選びの相談は、|プロフィールのLINEから。", "p3_desk")])

V["10"] = dict(title="「在宅可」は、いつから？", short="在宅はいつから", topic="在宅勤務を探す人へ", bgm="bright",
               format="時間の流れ：研修中の出社→週2日在宅の例へ切り替え、確認3点で整理", scenes=[
    {"type": "hook", "headline": "在宅OK。\n{初日から？}", "bg": "c_calendar",
     "card": {"head": "求人の例", "text": "{在宅OK}", "size": 84, "w": 520},
     "lines": ["在宅OK。初日から？"]},
    {"type": "quote", "telop": "{一言だけ}で決めない", "bg": "c_calendar_phone", "head": "求人の見出し（例）",
     "quote": ["{在宅OK}"], "stamp": "これだけで決めない", "stamp_at": 0.6,
     "lines": ["転職先を探すときは、|その一言だけで決めないでください。"]},
    {"type": "flow", "telop": "例：{在宅}が始まるまで", "tag": "例", "bg": "p6_office",
     "rows": [{"nodes": ["研修中は\n{出社}", "慣れたら\n週2日{在宅}"], "arrows": ["慣れてから"], "at": 0.15}],
     "note": "最初から{毎日在宅}とは違う", "note_at": 0.8,
     "lines": [L("例えば、研修中は出社、|慣れてから週2日在宅という条件なら、|最初から毎日在宅とは違います。",
                 "例えば、研修中は出社、|慣れてから週二日在宅という条件なら、|最初から毎日在宅とは違います。")]},
    {"type": "steps", "telop": "確認する{3つ}", "bg": "c_calendar",
     "items": [{"text": "始められる{時期}", "at": 0.3}, {"text": "週の{回数}", "at": 0.6}, {"text": "出社する{場所}", "at": 0.8}],
     "lines": ["確認するのは、始められる時期、|週の回数、出社する場所。"]},
    cta("{生活に合う}働き方を探すなら", "生活に合う働き方を探したい人は、|プロフィールのLINEから無料相談へ。", "a_home")])

V["11"] = dict(title="退職理由が、人間関係なら", short="退職理由が人間関係", topic="面接の答え方", bgm="calm",
               format="事実の整理：困った状況→次に重視することを順に並べる", scenes=[
    {"type": "hook", "center": True, "headline": "退職理由、人間関係。\n{どう言う？}", "bg": "p6_home",
     "lines": ["退職理由、人間関係。どう言う？"]},
    {"type": "quote", "telop": "無理に{言い換えなくていい}", "bg": "c_interview", "head": "よくある言い換え",
     "quote": ["「{成長したい}」"], "stamp": "必要はない", "stamp_at": 0.7,
     "lines": ["無理に「成長したい」へ|言い換える必要はありません。"]},
    {"type": "steps", "telop": "{事実}から次の希望へ", "bg": "p4_meeting",
     "items": [{"text": "指示が人によって{違った}", "at": 0.1}, {"text": "{相談先}が分からなかった", "at": 0.6},
               {"text": "次は{確認できる体制}を重視", "at": 1.2}],
     "lines": ["例えば、指示が人によって違い、|相談先も分からなかった。", "だから次は、|確認できる体制を重視したい。"]},
    {"type": "cards", "telop": "{誰が嫌いか}より", "bg": "p3_desk",
     "cards": [{"title": "何に困った？", "at": 0.3}, {"title": "どう働きたい？", "at": 0.7}],
     "lines": ["誰が嫌いかより、何に困って、|次はどう働きたいか。", "事実に沿って伝える方法です。"]},
    cta("{一人で}言葉にできないときは", "一人で言葉にできないときは、|プロフィールのLINEから相談へ。", "p5_home")])

V["12"] = dict(title="「成長したい」の次の一文", short="成長したいの次", topic="未経験の応募準備", bgm="bright",
               format="志望動機の組み立て：「成長したい」に経験・覚えること・担う仕事を足す", scenes=[
    {"type": "hook", "headline": "志望動機、\n{「成長したい」だけ？}", "bg": "p5_home",
     "card": {"head": "志望動機の例", "text": "{成長したい}です。", "size": 72, "w": 640},
     "lines": ["志望動機、「成長したい」だけ？"]},
    {"type": "cards", "telop": "{未経験}でも言葉にできる", "bg": "p8_book",
     "cards": [{"title": "覚えたいこと", "at": 0.45}, {"title": "担いたい仕事", "at": 0.7}],
     "lines": ["未経験の転職でも、|何を覚えて、どんな仕事を担いたいかまで|言葉にできます。"]},
    {"type": "build", "telop": "{一文}ずつ足す", "head": "志望動機の例", "bg": "p7_suggest",
     "pieces": [{"text": "接客で相手の{希望を聞いてきた}。", "tag": "経験", "at": 0.2},
                {"text": "次は{商品の知識}を身につけ、", "tag": "覚える", "at": 1.0},
                {"text": "{提案まで}担当したい。", "tag": "担う", "at": 1.55}],
     "lines": ["例えば、接客で相手の希望を聞いてきた。", "次は商品の知識を身につけ、|提案まで担当したい。"]},
    {"type": "flow", "telop": "{経験}と{応募先}を一本に", "bg": "p4_desk",
     "rows": [{"nodes": ["今の経験", "応募先の\n仕事"], "arrows": ["つなぐ"], "at": 0}],
     "note": "会社名だけ替える文章から{一歩}", "note_at": 1,
     "lines": ["今の経験と、応募先の仕事を|一本につなぐ。", "会社名だけ替える文章から、|一歩進めます。"]},
    cta("{応募準備}の相談は", "応募準備の相談は、|プロフィールのLINEから。", "p5_teach")])

V["13"] = dict(title="半年で辞めた。その次をどう話す", short="半年で退職", topic="短期離職のあとの応募", bgm="calm",
               format="期待・実際・次の確認：止まった応募画面から3つの準備へ", scenes=[
    {"type": "hook", "center": True, "headline": "半年で退職。\n{もう無理？}", "bg": "p3_phone",
     "lines": ["半年で退職。もう無理？"]},
    {"type": "quote", "telop": "{短い職歴}で止まっていない？", "bg": "p6_home", "head": "応募画面（説明用）",
     "quote": ["在籍期間：{半年}"],
     "lines": ["短い職歴が気になって、|次の応募で止まっていませんか。"]},
    {"type": "steps", "telop": "{隠す}より、用意する", "bg": "p5_home",
     "items": [{"text": "入社前に{期待したこと}", "at": 0.3}, {"text": "実際に{違ったこと}", "at": 0.55},
               {"text": "次は{何を確かめるか}", "at": 0.8}],
     "lines": ["期間を隠すより、|入社前に期待したこと、実際に違ったこと、|次は何を確かめるかを用意する。"]},
    {"type": "cards", "telop": "{繰り返さない}ための説明", "bg": "p4_desk",
     "cards": [{"title": "ミスマッチを", "sub": "繰り返さない", "at": 0.2}, {"title": "次の選び方", "sub": "まで考える", "at": 1.3}],
     "lines": ["同じミスマッチを|繰り返さないための説明です。", "短いからこそ、|次の選び方まで考えたい。"]},
    cta("{応募の不安}は", "応募の不安は、|プロフィールのLINEから無料相談へ。", "a_sunset")])

V["14"] = dict(title="退職して数か月、どう説明する", short="離職中の説明", topic="離職中の応募", bgm="calm",
               format="視点を広げる：空白だけの画面から、今の希望と準備まで引く", scenes=[
    {"type": "hook", "center": True, "headline": "退職して数か月。\n{どう話す？}", "bg": "a_home",
     "lines": ["退職して数か月。どう話す？"]},
    {"type": "quote", "telop": "{作らなくていい}", "bg": "p6_home", "head": "空白を埋めようとして…",
     "quote": ["立派な{勉強}や{活動}"], "stamp": "作る必要はない", "stamp_at": 0.75,
     "lines": ["空白があるからと、|立派な勉強や活動を作る必要はありません。"]},
    {"type": "steps", "telop": "{事実}に沿って伝える", "bg": "p5_home",
     "items": [{"text": "事情は{話せる範囲}で", "at": 0}, {"text": "今、考えている{仕事}", "at": 1.0},
               {"text": "今、{準備}していること", "at": 1.4}],
     "lines": ["その期間の事情は|話せる範囲で。", "今はどんな仕事を考え、|何を準備しているかを、|事実に沿って伝える方法があります。"]},
    {"type": "flow", "telop": "{空白の長さ}だけで終わらせない", "bg": "p3_desk",
     "rows": [{"nodes": ["空白の\n期間", "今の\n希望と準備"], "arrows": ["その先も"], "at": 0.1}],
     "lines": ["空白の長さだけで、|自分の説明を終わらせない。"]},
    cta("{書類や面接}で止まっているなら", "書類や面接で止まっている人は、|プロフィールのLINEから相談へ。", "p8_book")])

V["15"] = dict(title="不採用を、自分の価値にしない", short="不採用のあと", topic="転職で落ちたとき", bgm="calm",
               format="気持ちから直せる行動へ：通知→振り返る3つ→直すことを一つ", scenes=[
    {"type": "hook", "center": True, "headline": "転職で落ちた。\n{自分がダメ？}", "bg": "p6_home",
     "lines": ["転職で落ちた。自分がダメ？"]},
    {"type": "quote", "telop": "{一通}で全部を採点しない", "bg": "a_home", "head": "結果のお知らせ（説明用）",
     "quote": ["今回は{見送り}となりました"],
     "lines": ["結果の一通だけで、|自分の全部を採点しなくて大丈夫。"]},
    {"type": "steps", "telop": "振り返るなら{この三つ}", "bg": "p3_desk",
     "items": [{"text": "{応募条件}は合っていた？", "at": 0.15}, {"text": "{経験}を具体的に話せた？", "at": 0.45},
               {"text": "{仕事の理解}はできていた？", "at": 0.7}],
     "lines": ["振り返るなら、応募条件は合っていたか、|経験を具体的に話せたか、|仕事の理解はできていたか。この三つ。"]},
    {"type": "cards", "telop": "直せることを{一つ}選ぶ", "bg": "p5_home",
     "cards": [{"title": "自分のせいと", "sub": "決めない", "at": 0.5}, {"title": "直せること", "sub": "一つ選ぶ", "at": 1.2}],
     "lines": ["理由が分からない部分まで、|自分のせいと決めない。", "次に直せることを一つ選ぶ。"]},
    cta("{一緒に}応募を見直すなら", "一緒に応募を見直したい人は、|プロフィールのLINEから。", "a_sunset")])

V["16"] = dict(title="求人は保存した。でも応募できない", short="保存したけど応募できない", topic="働きながら転職", bgm="calm",
               format="帰宅後のPOV：疲れた帰り道→スマホに一行メモ→翌日一行足す", scenes=[
    {"type": "hook", "center": True, "headline": "求人は保存。\n{でも応募できない。}", "bg": "a_train",
     "lines": ["求人は保存。でも応募できない。"]},
    {"type": "quote", "telop": "{全部}終わらせなくていい", "bg": [["a_train", 0], ["a_home", 1]], "head": "帰宅後",
     "quote": ["履歴書まで{手が回らない}"],
     "lines": ["仕事から帰って、|履歴書まで手が回らない。", "そんな日は、|全部終わらせようとしなくていい。"]},
    {"type": "memo", "telop": "今日は{一つ}だけメモ", "title": "メモ", "bg": "p3_phone",
     "items": [{"text": "今の仕事で\n{担当していること}", "tag": "今日", "at": 0.5},
               {"text": "その仕事で\n{工夫したこと}", "tag": "明日", "at": 1.3}],
     "lines": ["今日は、今の仕事で担当していることを、|一つだけスマホにメモする。", "明日は、その仕事で工夫したことを|一つ足す。"]},
    {"type": "flow", "telop": "{短いメモ}も材料になる", "bg": "p5_home",
     "rows": [{"nodes": ["短い\nメモ", "応募書類"], "arrows": ["材料"], "at": 0.3}],
     "lines": ["短いメモも、|応募書類の材料になります。"]},
    cta("{経験の書き方}に迷ったら", "経験をどう書くか迷ったら、|プロフィールのLINEから相談へ。", "p6_home")])

V["17"] = dict(title="資格にお金を使う、その前に", short="資格の前に", topic="資格講座を申し込む前に", bgm="bright",
               format="申し込む前の確認：求人3枚の必須条件を見比べる", scenes=[
    {"type": "hook", "center": True, "headline": "その資格、\n{応募に必要？}", "bg": "p8_book",
     "lines": ["その資格、応募に必要？"]},
    {"type": "quote", "telop": "講座を{申し込む前}に", "bg": "c_budget_hands", "head": "まずやること",
     "quote": ["気になる仕事の{求人を3つ}見る"],
     "lines": ["未経験の転職が不安で、|講座を申し込む前に。"]},
    {"type": "cards", "telop": "{必須条件}を比べる", "bg": "p1_pc",
     "cards": [{"title": "求人A", "sub": "必須条件は？", "at": 0.15}, {"title": "求人B", "sub": "必須条件は？", "at": 0.3},
               {"title": "求人C", "sub": "必須条件は？", "at": 0.45}],
     "lines": [L("気になる仕事の求人を3つ見て、|必須条件に何が書いてあるかを比べてください。",
                 "気になる仕事の求人を三つ見て、|必須条件に何が書いてあるかを比べてください。")]},
    {"type": "steps", "telop": "書いてあるのは{どれ}？", "bg": "p4_desk",
     "items": [{"text": "{資格}なのか", "at": 0}, {"text": "{実務経験}なのか", "at": 0.3}, {"text": "{パソコン操作}なのか", "at": 0.65}],
     "lines": ["資格なのか、実務経験なのか、|パソコン操作なのか。"]},
    {"type": "cards", "telop": "準備が違えば", "bg": "c_budget", "vs": "＆",
     "cards": [{"title": "お金", "at": 0.6}, {"title": "時間", "at": 0.7}],
     "lines": ["必要な準備が違えば、|使うお金と時間も変わります。"]},
    cta("{仕事選び}から迷っているなら", "仕事選びから迷っている人は、|プロフィールのLINEから無料相談へ。", "p3_desk")])

V["18"] = dict(title="会社の口コミ、星だけで決めない", short="口コミの読み方", topic="応募先が選べない人へ", bgm="drive",
               format="口コミの読み解き：星の数から時期・部署・仕事内容へ、面接で確かめるメモへ", scenes=[
    {"type": "hook", "headline": "口コミ最悪。\n{その求人やめる？}", "bg": "p3_phone",
     "card": {"head": "口コミの例（説明用）", "text": "評価 {★☆☆☆☆}", "size": 72, "w": 620},
     "lines": ["口コミ最悪。その求人やめる？"]},
    {"type": "cards", "telop": "{低い評価}で止まっていない？", "bg": "p6_home", "vs": "→",
     "cards": [{"title": "気になる会社", "at": 0.1}, {"title": "低い評価", "sub": "で止まる", "at": 0.6}],
     "lines": ["気になる会社を見つけても、|低い評価で止まっていませんか。"]},
    {"type": "steps", "telop": "{セット}で確認", "bg": "p4_desk",
     "items": [{"text": "書かれた{時期}", "at": 0.15}, {"text": "{部署}", "at": 0.35}, {"text": "{仕事内容}", "at": 0.6}],
     "lines": ["読むときは、書かれた時期、部署、|仕事内容もセットで確認。", "同じ会社でも、|自分が入る職場の話とは限りません。"]},
    {"type": "memo", "telop": "気になる指摘は{面接で確認}", "title": "面接で確かめる", "bg": "c_interview",
     "items": [{"text": "気になった{指摘}", "tag": "1", "at": 0.3}, {"text": "自分が入る{職場}では？", "tag": "2", "at": 0.6}],
     "lines": ["気になる指摘は、|面接で確かめる項目に変える。", "星の数だけで|結論を急がない。"]},
    cta("{企業選び}の相談は", "企業選びの相談は、|プロフィールのLINEから。", "p4_meeting")])

V["19"] = dict(title="初めての内定、その場で決めない", short="内定の返事", topic="初めての内定", bgm="bright",
               format="返事の前の確認：内定通知→書面の4項目に順に印→返答期限", scenes=[
    {"type": "hook", "center": True, "headline": "初めての内定。\n{即答しない。}", "bg": "c_calendar_phone",
     "lines": ["初めての内定。即答しない。"]},
    {"type": "quote", "telop": "{返事を急ぎたく}なる", "bg": "p6_home", "head": "内定のお知らせ（説明用）",
     "quote": ["{内定}のご連絡"],
     "lines": ["やっと決まると、|安心して返事を急ぎたくなります。"]},
    {"type": "checklist", "telop": "{書面}で確認する4つ", "bg": "p4_desk",
     "items": [{"text": "{給与}", "at": 0.15}, {"text": "{仕事内容}", "at": 0.3}, {"text": "{勤務地}", "at": 0.45},
               {"text": "{入社日}", "at": 0.6}],
     "lines": ["その前に、給与、仕事内容、勤務地、入社日を、|提示された書面で確認。"]},
    {"type": "flow", "telop": "違えば{返答前}に", "bg": "c_interview",
     "rows": [{"nodes": ["面接で\n聞いた話", "書面"], "arrows": ["違う？"], "at": 0.1}],
     "note": "{返答前}に聞く", "note_at": 0.7,
     "lines": ["面接で聞いた話と違えば、|返答前に聞きましょう。"]},
    {"type": "cards", "telop": "{返答期限}も確認", "bg": "c_calendar",
     "cards": [{"title": "返答期限", "sub": "も確認", "at": 0.1}, {"title": "分からないこと", "sub": "を残さない", "at": 0.6}],
     "lines": ["返答期限も確認して、|分からないことを残さない。"]},
    cta("{選び方}に迷ったら", "転職先の選び方に迷ったら、|プロフィールのLINEから無料相談へ。", "a_sunset")])

V["20"] = dict(title="無料の転職相談、誰が払う？", short="無料相談の仕組み", topic="無料相談が不安な人へ", bgm="calm",
               format="料金の仕組み：求職者・MakeCareer・採用企業の流れを分けて見せる", scenes=[
    {"type": "hook", "center": True, "headline": "無料の転職相談。\n{あとで請求？}", "bg": "c_budget",
     "lines": ["無料の転職相談。あとで請求？"]},
    {"type": "flow", "telop": "{無料}の仕組み", "bg": "p6_office",
     "rows": [{"nodes": ["求職者", "MakeCareer"], "arrows": ["利用料 無料"], "at": 0.4, "size": 36},
              {"nodes": ["採用が決まった\n企業", "MakeCareer"], "arrows": ["紹介手数料"], "at": 1.0, "size": 36,
               "colors": ["orange", "teal"]}],
     "lines": ["メイクキャリアは、|求職者の利用料が無料。", "採用が決まった企業から、|紹介手数料を受け取る仕組みです。"]},
    {"type": "cards", "telop": "{決めていない}段階でも", "bg": "p1_pc",
     "cards": [{"title": "転職を", "sub": "決めていなくても", "at": 0.2}, {"title": "オンライン", "sub": "で相談", "at": 0.65}],
     "lines": ["転職を決めていない段階でも、|オンラインで相談できます。"]},
    {"type": "quote", "telop": "{まとまっていなくても}大丈夫", "bg": "p5_home", "at": 1,
     "quote": ["{経験}と{希望}を", "話すところから"],
     "lines": ["何を相談したいか、|まだまとまっていなくても大丈夫。", "経験と希望を話すところから。"]},
    cta("{相談の案内}は", "相談の案内は、|プロフィールのLINEへ。", "p6_office")])


# ---------------------------------------------------------------- hooks: a concrete object in every first frame
# fx = entrance (slam / down / left / punch), mark = circle / marker on the key part, stamp = red stamp + shake
D = "（説明用）"
HOOKS = {
    "01": dict(prop={"kind": "ad", "head": "求人の例", "text": "{昇給あり}", "size": 120, "w": 640}, fx="slam",
               mark="circle", stamp="安心？"),
    "02": dict(prop={"kind": "doc", "title": "応募メモ（例）", "rows": [["職種", "{初めて}"], ["給料", "{我慢？}"]], "hi": 1},
               fx="down", mark="circle", stamp="未経験だから？", stamp_dx=120),
    "03": dict(prop={"kind": "numbers", "items": [["月給", "+2万円"], ["通勤", "+30分"]]}, fx="slam", mark="circle",
               stamp="通勤も？"),
    "04": dict(prop={"kind": "ad", "head": "求人の例", "text": "未経験から\n{高収入}", "size": 110, "w": 700}, fx="left",
               mark="marker", stamp="毎月？"),
    "05": dict(prop={"kind": "qa", "q": "転職理由は？", "a": "{給料}です", "y": 900}, fx="down", mark="circle",
               stamp="言っていい？", stamp_dx=-170),
    "06": dict(prop={"kind": "code"}, fx="slam", mark=None, stamp="全員？"),
    "07": dict(prop={"kind": "icon", "icon": "phone", "text": "電話の窓口"}, fx="punch", mark=None, stamp="平気？"),
    "08": dict(prop={"kind": "icon", "icon": "bag", "text": "営業の仕事"}, fx="left", mark=None, stamp="全部 飛び込み？",
               stamp_dx=190),
    "09": dict(prop={"kind": "phone", "phone": "feed"}, fx="down", mark=None, stamp="毎日投稿？"),
    "10": dict(prop={"kind": "ad", "head": "求人の例", "text": "{在宅OK}", "size": 120, "w": 640}, fx="slam",
               mark="circle", stamp="初日から？"),
    "11": dict(prop={"kind": "doc", "title": "面接の準備メモ", "rows": [["退職理由", "{人間関係}"]]}, fx="down",
               mark="circle", stamp="どう言う？"),
    "12": dict(prop={"kind": "ad", "head": "志望動機の例", "text": "{成長したい}です。", "size": 92, "w": 780}, fx="left",
               mark="marker", stamp="だけ？"),
    "13": dict(prop={"kind": "doc", "title": "職歴" + D, "rows": [["前職", "退職"], ["在籍期間", "{半年}"]], "hi": 1},
               fx="slam", mark="circle", stamp="もう無理？"),
    "14": dict(prop={"kind": "doc", "title": "職歴" + D, "rows": [["前職", "退職"], ["いま", "{数か月}"]], "hi": 1},
               fx="down", mark="marker", stamp="どう話す？"),
    "15": dict(prop={"kind": "phone", "phone": "notice", "app": "メール", "title": "選考結果のお知らせ",
                     "body": "今回は見送りと…" + D}, fx="down", mark="circle", stamp="自分がダメ？", stamp_dx=120),
    "16": dict(prop={"kind": "phone", "phone": "saved"}, fx="left", mark="circle", stamp="応募できない", stamp_dx=150),
    "17": dict(prop={"kind": "icon", "icon": "book", "text": "資格講座"}, fx="punch", mark=None, stamp="必要？"),
    "18": dict(prop={"kind": "ad", "head": "口コミの例" + D, "text": "評価 {★}☆☆☆☆", "size": 88, "w": 760}, fx="slam",
               mark="circle", stamp="やめる？"),
    "19": dict(prop={"kind": "phone", "phone": "notice", "app": "メール", "title": "内定のご連絡", "body": D},
               fx="down", mark="circle", stamp="即答しない", stamp_dx=120),
    "20": dict(prop={"kind": "doc", "title": "請求書？" + D, "rows": [["相談料", "{¥？}"]]}, fx="slam", mark="circle",
               stamp="あとで請求？", stamp_dx=120),
}

# ---------------------------------------------------------------- cuts: a second framing or a related photo in every scene
COMPANION = {
    "p3_phone": "p3_desk", "p3_desk": "p3_phone", "p3_bakery": "p3_phone",
    "p4_desk": "p4_meeting", "p4_meeting": "p4_explain", "p4_explain": "p4_desk",
    "p5_home": "p5_street", "p5_serve": "p5_teach", "p5_teach": "p5_serve", "p5_street": "p5_home",
    "p6_office": "p6_train", "p6_home": "p6_office", "p6_train": "p6_home",
    "p7_suggest": "p7_teach", "p7_teach": "p7_suggest", "p8_book": "p8_book@0.66",
    "p1_pc": "p1_support", "p1_support": "p1_pc",
    "c_headset": "c_headset_hands", "c_headset_hands": "c_headset", "c_interview": "c_interview_back",
    "c_interview_back": "c_interview", "c_budget": "c_budget_hands", "c_budget_hands": "c_budget",
    "c_calendar": "c_calendar_phone", "c_calendar_phone": "c_calendar",
    "a_train": "a_train@0.7", "a_home": "a_home@0.72", "a_sunset": "a_sunset@0.75", "b_street": "b_street@0.72",
}


def pieces(sc):
    """(line index + fraction) where each subtitle piece after the first starts, by characters."""
    out = []
    for j, ln in enumerate(sc["lines"]):
        text = ln["text"] if isinstance(ln, dict) else ln
        parts = text.split("|")
        n, acc = sum(len(x) for x in parts), 0
        if j:
            out.append(float(j))
        for x in parts[:-1]:
            acc += len(x)
            out.append(j + acc / n)
    return out


def add_cuts(sc):
    """Switch the background at the subtitle pieces: original → companion → original … (about every 2–3 s)."""
    if sc["type"] == "hook" or not isinstance(sc.get("bg"), str):
        return
    a = sc["bg"]
    b = COMPANION.get(a, a + "@0.7")
    at = pieces(sc)
    if not at:
        return
    bg = [[a, 0]]
    for k, x in enumerate(at[:3]):
        bg.append([b if k % 2 == 0 else a, round(x, 3)])
    sc["bg"] = bg


def finish(n, v):
    h = HOOKS[n]
    first = v["scenes"][0]
    prop = dict(h["prop"])
    hook = {"type": "hook", "headline": first["headline"], "bg": first["bg"], "fx": h["fx"], "stamp": h["stamp"],
            "prop": prop, "lines": first["lines"]}
    hook["mark"] = h.get("mark") or ""
    if "stamp_dx" in h:
        hook["stamp_dx"] = h["stamp_dx"]
    v["scenes"][0] = hook
    for sc in v["scenes"][1:]:
        add_cuts(sc)


def main():
    os.makedirs(os.path.join(HERE, "specs"), exist_ok=True)
    for n, v in V.items():
        finish(n, v)
        sid = f"MC_{n}_{v['short']}"
        spec = {"id": sid, "title": v["title"], "format": v["format"], "topic": v["topic"], "voice": VOICE,
                "bgm": v["bgm"], "scenes": v["scenes"]}
        with open(os.path.join(HERE, "specs", f"{sid}.json"), "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print(len(V), "specs")


if __name__ == "__main__":
    main()
