"""Generation prompt construction migrated unchanged from the legacy server."""

from ..config import REQUIRED_GARMENT_LOCKS


def build_generation_prompt(product, style, locks, model_profile=None, template="", user_prompt="", workflow="tryon", negative_prompt=""):
    analysis = product.get("analysis", {})
    auto_locks = analysis.get("locks", []) if isinstance(analysis.get("locks", []), list) else []
    all_locks = list(dict.fromkeys(REQUIRED_GARMENT_LOCKS + [str(x) for x in auto_locks + list(locks) if str(x).strip()]))
    has_scene_reference = any(asset.get("kind") in {"场景图","场景参考图","背景图","风格参考"} for asset in product.get("assets",[]))
    garment_parts = [asset.get("kind") for asset in product.get("assets", []) if asset.get("kind") in {"套装整体图", "套装上衣", "套装下装", "套装内搭"}]
    set_rule = ("这是多件套装商品。必须同时保留并正确穿着以下独立部件：" + "、".join(dict.fromkeys(garment_parts)) + "。每张部件图只代表对应部件，严禁把上衣、下装、内搭融合成一件衣服，严禁漏掉、互换或改变任一部件。") if product.get("product_type") == "set" or garment_parts else "这是单品商品，只生成该单品，不擅自增加配套服装设计。"
    if model_profile:
        model_rule = (f"输入图1仅是人物身份参考：{model_profile['name']}，身高{model_profile.get('height','未设置')}，"
                      f"体重{model_profile.get('weight','未设置')}，体型{model_profile.get('body_type','未设置')}。"
                      "保持图1人物的脸部特征、发型、年龄感、肤色和身材比例。输入图2及后续图片仅是商品服装参考，人物参考不得覆盖服装设计。")
    else:
        model_rule = "所有输入图都是商品服装参考。未提供固定人物，请生成自然真实的年轻成年女性模特。"
    task_rules = {
        "tryon": "执行AI换装：生成真人实际穿着该商品的完整上身效果。",
        "scene": "执行AI换场景：保留人物和服装，仅重建指定场景、光线、阴影与色调。",
        "recolor": "执行服装改色：仅调整用户明确要求的颜色，结构、材质和细节完全不变。",
        "model": "执行模特替换：服装完全不变，使用指定品牌模特的身份与身材。",
        "detail": "生成适合淘宝详情页使用的高质量产品视觉素材。",
    }
    protection_prompt = (
        "【最高优先级服装一致性保护】上传商品是唯一款式标准。必须逐项保持："
        f"{'、'.join(all_locks)}。保持原商品颜色、色相和明暗关系；保持面料组织、纹理、厚薄和垂坠感；"
        "保持廓形、松量、肩线、袖型、领型、衣长和下摆；保持纽扣数量、位置、材质和形状；"
        "保持口袋数量、位置、开口和结构；保持图案内容、比例、方向和排列；保持品牌可见细节但不得凭空生成Logo。"
        "严禁改色、改款、增减口袋或纽扣、增加腰带/褶皱/印花/饰边等不存在设计，严禁把开衫变套头、长款变短款。"
        "若创意描述与商品保护冲突，以商品保护为准。"
    )
    prompt = (
        f"{task_rules.get(workflow, task_rules['tryon'])}以输入的服装商品图为唯一服装参考。用途和风格：{style}。"
        f"拍摄质感：{template or '真实自然的商业摄影'}。场景、动作与表情要求：{user_prompt or '自然站姿或行走姿态，表情放松自然'}。{model_rule}"
        f"{'最后一张输入图是场景参考，只参考其空间、构图、光线和氛围，不复制其中人物或商品。' if has_scene_reference else ''}"
        "画面主体必须是一位真实自然的年轻成年女性模特，模特必须实际穿着输入图片中的服装，展示自然上身效果；"
        "必须看到模特的头部、身体和穿着状态，优先生成正面全身或大半身构图。"
        f"商品名称：{product.get('name', '')}；颜色：{product.get('color', '')}；面料：{product.get('fabric', '')}。"
        f"版型：{analysis.get('fit', '')}；工艺：{analysis.get('craft', '')}；细节：{'、'.join(analysis.get('details', [])) if isinstance(analysis.get('details', []), list) else ''}。"
        f"{set_rule}{protection_prompt}"
        f"【排除内容】{negative_prompt or '畸形手脚、多余手指、多余人物、重复肢体、身体扭曲、服装变形、错误文字、水印、Logo、低清晰度、过度磨皮'}。排除内容只能限制画面缺陷，不能取消或削弱商品一致性保护。"
        "画面真实自然，人物解剖和身体比例正确，不拉长、不压扁、不扭曲身体或服装；保持原商品横纵比例、衣长和宽松度。手部自然，服装主体完整清晰，光线专业，无文字、无Logo、无水印、无拼图。"
        "禁止只生成单独衣服、悬空衣服、衣架、平铺图、假人模特或无头模特。"
    )
    return prompt, all_locks
