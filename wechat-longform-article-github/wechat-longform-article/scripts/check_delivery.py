#!/usr/bin/env python3
"""离线交付风险门禁；不联网、不上传、不执行HTML，不是微信验收。
python check_delivery.py final.html [--json] [--image-manifest internal.json]
退出0仅表示静态通过；1存在风险；2输入错误。微信、实体手机始终pending。
官方URL不证明字节、解码或持久性；内部图片清单只核对终稿一致性，不验证真实性。
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

OFFICIAL_HOST = "mmbiz.qpic.cn"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
BLOCKS = {"p", "div", "section", "article", "figure", "figcaption", "blockquote", "li", "td", "h1", "h2", "h3", "h4", "h5", "h6"}
ACTIVE = {"script", "button", "input", "select", "textarea", "form", "iframe", "object", "embed", "audio", "video", "details", "summary"}
INVISIBLE = {"head", "script", "style", "template", "noscript"}
PLACEHOLDER = re.compile(r"\bTODO\b|待补充|在这里写|图为某某|封面图注|占位(?:图|符)?|example\.com|\{\{[^}]+\}\}|[【\[(（][^【】\[\]()（）\r\n：:，,。]{0,16}待(?:填|核验|核|补)(?:充)?\s*(?:[：:][^【】\[\]()（）\r\n]*)?[】\])）]|(?:^|\n)\s*待(?:填|核验|核|补)\s*(?:[：:][^\r\n]*)?\s*$", re.I)
TOOL_LABEL = re.compile(r"AICost|GPT[\s_-]*image[\s_-]*2|AI\s*(?:生成|绘制)|人工智能生成|(?:模型|平台|工具).{0,12}(?:生成|绘制)|由.{0,24}(?:生成|绘制)|仅供参考|不代表.{0,20}(?:实验|使用|效果)|并非.{0,12}(?:实测|真实实验)|效果以实际.{0,8}为准", re.I)
# 显式图注全部扫描；新增指图词只兜底80字内的邻图短标签，避免把技术讨论整段当图注。
ADJACENT_LABEL = re.compile(r"^(?:(?:本图|此图|图片|配图|图像|插图|示意图|生成工具|图源|来源|工具|模型|平台)[：:\s]|(?:本图|此图|图片|配图|图像|插图).{0,16}(?:生成|绘制)|由.{0,24}(?:生成|绘制)|使用.{0,24}(?:生成|绘制))|^(?:AICost|GPT[\s_-]*image[\s_-]*2(?:\.[\w-]+)?|AI\s*生成)(?:[\s/，,、+：:；;|_-]*(?:AICost|GPT[\s_-]*image[\s_-]*2(?:\.[\w-]+)?|AI\s*生成))*[。.!！\s]*$|^(?=[\s\S]{1,80}$)(?:这张图|上图|下图|该图)|仅供参考|不代表.{0,20}(?:实验|使用|效果)|并非.{0,12}(?:实测|真实实验)|效果以实际.{0,8}为准", re.I)
AUTH_KEYS = {"accesstoken", "token", "authtoken", "authorization", "auth", "cookie", "signature", "sign", "sig", "expires", "expiry", "expiration", "exp", "policy", "credential", "credentials", "ossaccesskeyid", "awsaccesskeyid", "keypairid", "securitytoken", "mediaid", "apikey", "accesskey", "accesskeyid", "xexpires", "authkey", "jwt", "hmac", "ticket", "deadline"}


def compact(text):
    return re.sub(r"[\u200b-\u200f\ufeff]", "", text).strip()


def source_issues(src):
    """只看语法，不请求URL。消息不回显URL/认证值。"""
    if not src or not src.strip():
        return ["empty_image_src"]
    value = src.strip()
    decoded = unquote(value)
    issues = []
    if re.search(r"\s|[<>\[\]{}]|\.\.\.|placeholder|example\.(?:com|org)|\bTODO\b|(?:^|/)your[_-]", decoded, re.I):
        issues.append("placeholder_or_invalid_image_url")
    try:
        url = urlsplit(value)
        host = url.hostname
        url.port  # 只校验非法端口
    except ValueError:
        return issues + ["invalid_image_url"]
    if url.scheme.lower() not in {"http", "https"} or not url.netloc:
        return issues + ["forbidden_image_scheme_or_relative_path"]
    if url.username is not None or url.password is not None:
        issues.append("authenticated_image_url")
    for key, _ in parse_qsl(url.query, keep_blank_values=True):
        normalized = re.sub(r"[-_]", "", unquote(key)).lower()
        if normalized in AUTH_KEYS or normalized.startswith(("xamz", "xgoog", "xoss", "qsign")):
            issues.append("authenticated_or_signed_image_url")
            break
    if re.search(r"/(?:tmp|temp|temporary)(?:/|[-_.])|/images/generations|oaidalleapi|/get_temp_url", decoded, re.I):
        issues.append("temporary_image_url")
    if host != OFFICIAL_HOST:
        issues.append("nonofficial_image_url_pending")
    if not url.path or url.path == "/" or url.fragment:
        issues.append("incomplete_image_url")
    return issues


def dimension(attrs, name):
    values = [attrs.get(name, "")]
    values += re.findall(r"(?:^|;)\s*" + name + r"\s*:\s*([^;]+)", attrs.get("style", ""), re.I)
    for value in values:
        match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(?:px)?\s*(?:!important)?\s*", str(value), re.I)
        if match and float(match.group(1)) == 1:
            return 1
    return None


class DeliveryParser(HTMLParser):
    """轻量流式栈和可见文本/图片事件，不模拟浏览器DOM。"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.events = []
        self.images = []
        self.errors = []
        self.block = 0

    def error(self, code, image=None):
        issue = {"code": code}
        if image is not None:
            issue["image"] = image
        if issue not in self.errors:
            self.errors.append(issue)

    def handle_starttag(self, tag, pairs):
        attrs = {key: (value or "") for key, value in pairs}
        style = attrs.get("style", "")
        inherited = self.stack[-1] if self.stack else {"hidden": False, "caption": False, "prose": False, "block": 0}
        hidden = inherited["hidden"] or tag in INVISIBLE or "hidden" in attrs or bool(re.search(r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden|content-visibility\s*:\s*hidden)\b", style, re.I))
        caption = inherited["caption"] or tag in {"figcaption", "figure"} or bool(re.search(r"caption|图注", attrs.get("class", "") + " " + attrs.get("id", ""), re.I))
        size = re.search(r"font-size\s*:\s*(\d+(?:\.\d+)?)px", style, re.I)
        caption = caption or bool(size and float(size.group(1)) <= 13)
        if tag in BLOCKS:
            self.block += 1
        frame = {"tag": tag, "hidden": hidden, "caption": caption, "prose": (tag == "p") if tag in BLOCKS else inherited["prose"], "block": self.block if tag in BLOCKS else inherited["block"]}
        if tag in ACTIVE:
            self.error("interactive_content")
        if tag == "style" or (tag == "link" and "stylesheet" in attrs.get("rel", "").lower()):
            self.error("noninline_styles")
        if tag == "base" or (tag == "meta" and attrs.get("http-equiv", "").lower() == "refresh"):
            self.error("document_redirect_or_base")
        if any(key.startswith("on") for key in attrs) or attrs.get("contenteditable", "false").lower() != "false":
            self.error("interactive_attribute")
        if attrs.get("role", "").lower() == "toolbar" or re.search(r"copy[-_ ]?(?:toolbar|button|tools?|bar)|复制工具栏", attrs.get("class", "") + " " + attrs.get("id", ""), re.I):
            self.error("copy_toolbar")
        if any(re.match(r"\s*(?:javascript|vbscript):", value, re.I) for key, value in attrs.items() if key in {"href", "src", "action"}):
            self.error("active_url")
        if tag == "img":
            index = len(self.images) + 1
            self.images.append(attrs)
            self.events.append(("img", index))
            if sum(key == "src" for key, _ in pairs) > 1:
                self.error("duplicate_image_src", index)
            for code in source_issues(attrs.get("src", "")):
                self.error(code, index)
            if "srcset" in attrs or "data-src" in attrs or "data-original" in attrs:
                self.error("unverified_alternative_image_source", index)
            if dimension(attrs, "width") == 1 and dimension(attrs, "height") == 1:
                self.error("explicit_1x1_image", index)
            if PLACEHOLDER.search(attrs.get("alt", "")) or PLACEHOLDER.search(attrs.get("src", "")):
                self.error("image_placeholder", index)
            if not attrs.get("alt", "").strip():
                self.error("missing_image_alt", index)
            if not hidden and TOOL_LABEL.search(compact(attrs.get("alt", "") + " " + attrs.get("title", ""))):
                self.error("forbidden_image_label", index)
        if tag not in VOID:
            self.stack.append(frame)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]["tag"] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        frame = self.stack[-1] if self.stack else {"hidden": False, "caption": False, "prose": False, "block": 0}
        if frame["hidden"] or not data:
            return
        if self.events and self.events[-1][0] == "text" and self.events[-1][1]["block"] == frame["block"]:
            self.events[-1][1]["text"] += data
            self.events[-1][1]["caption"] |= frame["caption"]
        else:
            self.events.append(("text", {"text": data, "block": frame["block"], "caption": frame["caption"], "prose": frame["prose"]}))


def check_delivery(html, manifest=None):
    parser = DeliveryParser()
    parser.feed(html)
    parser.close()
    events = [(kind, item) for kind, item in parser.events if kind == "img" or compact(item["text"])]
    if not any(kind == "text" and compact(item["text"]) for kind, item in events):
        parser.error("empty_visible_article")
    for position, (kind, item) in enumerate(events):
        if kind != "text":
            continue
        text = compact(item["text"])
        if PLACEHOLDER.search(text):
            parser.error("visible_placeholder")
        adjacent = any(0 <= near < len(events) and events[near][0] == "img" for near in (position - 1, position + 1))
        label = item["caption"] or (adjacent and ADJACENT_LABEL.search(text))
        if label and TOOL_LABEL.search(text):
            parser.error("forbidden_caption_or_adjacent_label")
    pending = ["微信粘贴保存待核验：需本次最终HTML真实Ctrl+A/C、目标账号粘贴、保存、关闭重开、桌面逐图核对。", "实体手机预览待核验：数量、画面、顺序、alt、图注、许可和布局。"]
    if any(issue["code"] == "nonofficial_image_url_pending" for issue in parser.errors):
        pending.append("非官方正文图片URL承载待核验；严格默认不通过。")
    evidence = "not_provided"
    if manifest is None:
        if parser.images:
            pending.append("图片真实HTTP字节、完整verify/load、宽高均>1、非占位与原图画面对照待核验；URL形式不作证据。")
    else:
        records = manifest.get("images") if isinstance(manifest, dict) else None
        if not isinstance(records, list):
            parser.error("invalid_image_manifest")
        else:
            evidence = "provided_records_checked_not_independently_verified"
            if len(records) != len(parser.images):
                parser.error("manifest_image_count_mismatch")
            for index, (attrs, record) in enumerate(zip(parser.images, records), 1):
                if not isinstance(record, dict):
                    parser.error("invalid_image_record", index)
                    continue
                if record.get("src") != attrs.get("src") or record.get("alt") != attrs.get("alt"):
                    parser.error("manifest_order_url_or_alt_mismatch", index)
                dimensions = [record.get("width"), record.get("height")]
                valid_size = all(type(n) is int and n > 1 for n in dimensions)
                status = record.get("http_status")
                if not (type(status) is int and 200 <= status < 300 and valid_size and all(record.get(key) is True for key in ("verify", "load", "visual_match"))):
                    parser.error("incomplete_image_verification_record", index)
            pending.append("图片清单仅核对与终稿一致性；实测记录真实性、授权与未来持久性未由此离线脚本证明。")
    return {"static_pass": not parser.errors, "status": "static_pass_wechat_pending" if not parser.errors else "static_failed", "ready_to_publish": False, "wechat_status": "pending", "physical_phone_status": "pending", "image_count": len(parser.images), "image_evidence": evidence, "errors": parser.errors, "pending": pending, "scope": "offline_static_gate_only"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html_file", type=Path)
    ap.add_argument("--json", action="store_true", help="输出JSON；不写报告或改动HTML")
    ap.add_argument("--image-manifest", type=Path, help="本次真实验证的内部图序/alt/字节解码记录（非发布验收）")
    args = ap.parse_args()
    try:
        html = args.html_file.read_text(encoding="utf-8-sig")
        manifest = json.loads(args.image_manifest.read_text(encoding="utf-8-sig")) if args.image_manifest else None
        if args.image_manifest and not isinstance(manifest, dict):
            raise ValueError("图片清单必须是JSON对象")
    except (OSError, UnicodeError, ValueError):
        print("[错误] 无法读取UTF-8 HTML或有效JSON图片清单。", file=sys.stderr)
        return 2
    report = check_delivery(html, manifest)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("静态规则：" + ("通过" if report["static_pass"] else "不通过"))
        print("图片数量：" + str(report["image_count"]))
        for issue in report["errors"]:
            print("[失败] " + issue["code"] + ("（第%d张图）" % issue["image"] if "image" in issue else ""))
        for item in report["pending"]:
            print("[pending] " + item)
        print("ready_to_publish: false（离线风险门禁不能替代真实微信验收）")
    return 0 if report["static_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
