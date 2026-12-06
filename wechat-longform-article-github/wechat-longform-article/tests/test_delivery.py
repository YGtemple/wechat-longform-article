"""交付风险规则的合成夹具；没有网络/公众号/浏览器或实体手机验收。"""
import html
import json
from pathlib import Path
import unittest

from test_scripts import ROOT, FIX, cli, fixture, load

delivery = load("check_delivery")
URL = "https://mmbiz.qpic.cn/mmbiz_png/LocalSyntheticImageAlpha/640?wx_fmt=png"
URL2 = "http://mmbiz.qpic.cn/mmbiz_jpg/LocalSyntheticImageBeta/0?wx_fmt=jpeg"


def image(src=URL, alt="屏幕显示产品功能入口", extra=""):
    return '<img src="' + html.escape(src, quote=True) + '" alt="' + html.escape(alt, quote=True) + '" ' + extra + '>'


def article(img=None, caption="界面中的按钮对应前文介绍的功能入口"):
    return "<article><p>这里讨论产品功能与AI技术。</p><figure>" + (image() if img is None else img) + "<figcaption>" + caption + "</figcaption></figure></article>"


def record(src=URL, alt="屏幕显示产品功能入口", **changes):
    result = {"src": src, "alt": alt, "http_status": 200, "verify": True, "load": True, "width": 1200, "height": 800, "visual_match": True}
    result.update(changes)
    return result


class DeliveryGate(unittest.TestCase):
    def codes(self, result):
        return {item["code"] for item in result["errors"]}

    def reject(self, body, expected):
        result = delivery.check_delivery(body)
        self.assertFalse(result["static_pass"], result)
        self.assertIn(expected, self.codes(result))
        self.assertIs(result["ready_to_publish"], False)
        return result

    def test_official_http_and_https_static_only(self):
        for url in [URL, URL2, URL.replace("mmbiz.qpic.cn", "MMBIZ.QPIC.CN")]:
            with self.subTest(url=url):
                result = delivery.check_delivery(article(image(url)))
                self.assertTrue(result["static_pass"], result)
                self.assertIs(result["ready_to_publish"], False)
                self.assertEqual(result["wechat_status"], "pending")
                self.assertEqual(result["physical_phone_status"], "pending")
                self.assertEqual(result["image_evidence"], "not_provided")
                self.assertTrue(any("真实HTTP字节" in item for item in result["pending"]))

    def test_empty_and_forbidden_sources(self):
        for src, code in [("", "empty_image_src"), ("   ", "empty_image_src"), ("data:image/png;base64,YQ==", "forbidden_image_scheme_or_relative_path"), ("file:///C:/image.png", "forbidden_image_scheme_or_relative_path"), ("blob:https://mmbiz.qpic.cn/id", "forbidden_image_scheme_or_relative_path"), ("assets/image.png", "forbidden_image_scheme_or_relative_path"), ("/images/a.png", "forbidden_image_scheme_or_relative_path"), ("//mmbiz.qpic.cn/a.png", "forbidden_image_scheme_or_relative_path")]:
            with self.subTest(src=src):
                self.reject(article(image(src)), code)
        self.reject(article('<img alt="功能入口">'), "empty_image_src")

    def test_nonofficial_and_deceptive_hosts_pending(self):
        for src in ["https://cdn.example.org/image.png", "https://mmbiz.qpic.cn.evil.invalid/image.png", "https://qpic.cn/image.png", "https://mmbiz.qpic.cn@evil.invalid/image.png"]:
            result = self.reject(article(image(src)), "nonofficial_image_url_pending")
            self.assertTrue(any("非官方" in pending for pending in result["pending"]))

    def test_auth_and_signed_parameters_fail_without_echoing_values(self):
        for key in ["access_token", "ACCESS_TOKEN", "%61ccess_token", "token", "signature", "sign", "sig", "expires", "X-Amz-Signature", "X-Goog-Credential", "OSSAccessKeyId", "x-oss-signature", "Cookie", "Authorization", "media_id", "api_key", "auth_key", "q-signature", "jwt"]:
            with self.subTest(key=key):
                result = self.reject(article(image(URL + "&" + key + "=synthetic-secret-do-not-print")), "authenticated_or_signed_image_url")
                self.assertNotIn("synthetic-secret-do-not-print", json.dumps(result))
        self.reject(article(image("https://" + "synthetic-user:" + "synthetic-pass@" + "mmbiz.qpic.cn/mmbiz_png/a/0")), "authenticated_image_url")

    def test_temporary_generated_image_urls(self):
        for src in ["https://mmbiz.qpic.cn/tmp/image.png", "https://mmbiz.qpic.cn/temporary/image.png", "https://mmbiz.qpic.cn/v1/images/generations/image.png", "https://oaidalleapiprodscus.blob.core.windows.net/a.png"]:
            self.reject(article(image(src)), "temporary_image_url")

    def test_invalid_and_placeholder_urls(self):
        for src, code in [("https://mmbiz.qpic.cn/", "incomplete_image_url"), (URL + "#image", "incomplete_image_url"), ("https://mmbiz.qpic.cn:bad/a.png", "invalid_image_url"), ("https://mmbiz.qpic.cn/a/{id}/0", "placeholder_or_invalid_image_url"), ("https://mmbiz.qpic.cn/placeholder/0", "placeholder_or_invalid_image_url")]:
            self.reject(article(image(src)), code)

    def test_explicit_one_pixel_placeholder_attributes_and_css(self):
        for attrs in ['width="1" height="1"', 'width="1px" style="height:1px"', 'style="width:1px !important;height:1px"']:
            self.reject(article(image(extra=attrs)), "explicit_1x1_image")
        self.assertTrue(delivery.check_delivery(article(image(extra='width="1200" height="800"')))["static_pass"])

    def test_image_alt_and_alternative_sources(self):
        self.reject(article(image(alt="")), "missing_image_alt")
        self.reject(article(image(alt="AI生成")), "forbidden_image_label")
        for attrs in ['srcset="data:image/png;base64,YQ== 2x"', 'data-src="assets/a.png"', 'data-original="file:///a.png"']:
            self.reject(article(image(extra=attrs)), "unverified_alternative_image_source")
        self.reject(article(image(extra='src="data:image/png;base64,YQ=="')), "duplicate_image_src")

    def test_prohibited_caption_labels(self):
        captions = ["AICost", "GPT-image-2", "AI生成", "AI 生成", "人工智能生成", "由某平台生成", "使用某模型生成", "示意图仅供参考", "不代表真人实验或使用效果", "仅供参考", "效果以实际使用为准"]
        for caption in captions:
            with self.subTest(caption=caption):
                self.reject(article(caption=caption), "forbidden_caption_or_adjacent_label")

    def test_split_and_encoded_visible_caption(self):
        for caption in ["AI<span>Cost</span>", "GPT-<em>image</em>-2", "&#65;I生成", "AI\u200b生成"]:
            self.reject(article(caption=caption), "forbidden_caption_or_adjacent_label")

    def test_adjacent_labels_before_and_after_image(self):
        for text in ["AICost", "GPT-image-2", "图片：由某模型生成", "示意图仅供参考", "不代表真人实验或使用效果"]:
            for wrapper in ["p", "div", "span"]:
                label = "<" + wrapper + ">" + text + "</" + wrapper + ">"
                for fragment in [label + image(), image() + label]:
                    self.reject("<article><p>有效正文论证。</p>" + fragment + "</article>", "forbidden_caption_or_adjacent_label")

    def test_explicit_small_caption_and_caption_class(self):
        for label in ['<p style="font-size:13px">AICost 提供生成工具</p>', '<p class="image-caption">GPT-image-2 技术示意</p>']:
            self.reject("<p>正文。</p>" + image() + label, "forbidden_caption_or_adjacent_label")

    def test_fourteen_pixel_ai_aside_without_image_is_prose(self):
        text = "AICost 与 GPT-image-2计费方式影响生成成本"
        for tag in ["p", "div"]:
            body = '<' + tag + ' style="font-size:14px;background:#eef4f1">' + text + '</' + tag + '>'
            with self.subTest(tag=tag):
                result = delivery.check_delivery(body)
                self.assertTrue(result["static_pass"], result)
                self.assertIs(result["ready_to_publish"], False)
                self.assertEqual(result["wechat_status"], "pending")
                self.assertEqual(result["physical_phone_status"], "pending")

    def test_explicit_fourteen_pixel_captions_still_fail(self):
        for tag, attrs in [("figcaption", ""), ("p", 'class="image-caption"'), ("p", 'id="图注"')]:
            body = '<' + tag + ' ' + attrs + ' style="font-size:14px">AICost 与 GPT-image-2</' + tag + '>'
            self.reject(body, "forbidden_caption_or_adjacent_label")
        self.reject('<figure><p style="font-size:14px">AI生成</p></figure>', "forbidden_caption_or_adjacent_label")

    def test_deictic_caption_labels_before_and_after_image(self):
        labels = ["这张图由 AICost 生成。", "上图为GPT-image-2生成", "下图为GPT-image-2绘制", "该图展示AI生成结果"]
        for text in labels:
            label = '<p style="font-size:15px">' + text + '</p>'
            for fragment in [label + image(), image() + label]:
                with self.subTest(text=text, before=fragment.startswith("<p")):
                    self.reject('<article><p>有效正文论证。</p>' + fragment + '</article>', "forbidden_caption_or_adjacent_label")

    def test_split_and_encoded_deictic_labels_require_real_image_node(self):
        labels = ["这张图由 AI<span>Cost</span> 生成。", "上图为GPT-<em>image</em>-2生成", "该图展示&#65;I生成结果", "下图由AICost&#32;生成", "这张图由AI\u200bCost生成"]
        for text in labels:
            label = '<p style="font-size:15px">' + text + '</p>'
            for fragment in [label + image(), image() + label]:
                with self.subTest(text=text, has_image=True):
                    self.reject(fragment, "forbidden_caption_or_adjacent_label")
            for body in [label, '<!--' + image() + '-->' + label, '<p>&lt;img src="内部示例"&gt;</p>' + label]:
                with self.subTest(text=text, has_image=False):
                    self.assertTrue(delivery.check_delivery(body)["static_pass"])

    def test_deictic_label_requires_actual_adjacency_and_short_text(self):
        label = '<p style="font-size:15px">这张图由 AICost 生成。</p>'
        separating_prose = '<p>这一段是图与标签之间独立的有效论证。</p>'
        for body in [image() + separating_prose + label, label + separating_prose + image()]:
            self.assertTrue(delivery.check_delivery(body)["static_pass"])
        long_prose = '<p style="font-size:15px">这张图引出了关于 AICost 与 GPT-image-2 计费方式的讨论。' + '我们还需要结合成本、输入规模与实际输出解释技术边界。' * 5 + '</p>'
        self.assertTrue(delivery.check_delivery(image() + long_prose)["static_pass"])

    def test_chinese_template_placeholders_fail_but_normal_narrative_passes(self):
        placeholders = ["【开篇待填】", "【数据待核】", "【待填：画面主体…】", "【正文待补】", "【图片待核验】", "[待补：证据来源]", "（待核验：图片URL）", "待填", "待核", "待核验", "待补", "待填：实际数字", "待核验:图片URL", "【数据<span>待</span>核】", "&#12304;开篇待填&#12305;"]
        for text in placeholders:
            with self.subTest(text=text):
                self.reject('<p>' + text + '</p>', "visible_placeholder")
        for text in ["对尚待核实的观点应保持谨慎。", "这项结论仍待核验，暂不下定论。", "系统等待填写完成后提交。", "（对尚待核实的观点应保持谨慎。）", "【对尚待核实的观点应保持谨慎】"]:
            with self.subTest(narrative=text):
                self.assertTrue(delivery.check_delivery('<p>' + text + '</p>')["static_pass"])
        hidden = '<p>有效正文。</p><!--【开篇待填】--><div hidden>【数据待核】</div>'
        self.assertTrue(delivery.check_delivery(hidden)["static_pass"])

    def test_oracle_regressions_cli_exit_codes_and_pending(self):
        cases = [("aside", '<p style="font-size:14px;background:#eef4f1">AICost 与 GPT-image-2计费方式影响生成成本</p>', 0), ("caption", image() + '<p style="font-size:15px">这张图由 AICost 生成。</p>', 1), ("no-image", '<p style="font-size:15px">这张图由 AICost 生成。</p>', 0)]
        cases += [("placeholder-" + str(index), '<p>' + text + '</p>', 1) for index, text in enumerate(["【开篇待填】", "【数据待核】", "【待填：画面主体…】"])]
        for name, body, code in cases:
            with self.subTest(name=name):
                result = cli("check_delivery", fixture("oracle-" + name + ".html", body), "--json")
                self.assertEqual(result.returncode, code, result.stdout)
                report = json.loads(result.stdout)
                self.assertIs(report["ready_to_publish"], False)
                self.assertEqual(report["wechat_status"], "pending")
                self.assertEqual(report["physical_phone_status"], "pending")

    def test_ordinary_ai_and_aicost_topic_prose_is_allowed(self):
        prose = "<p>本文讨论 AICost 与 GPT-image-2 的API计费，AI生成技术的发展也影响行业。</p>"
        for body in [prose, prose + image() + "<p>这里接着分析产品成本与技术边界。</p>", "<p>正常正文。</p>" + image() + prose, image() + prose.replace("<p>","<div>").replace("</p>","</div>")]:
            result = delivery.check_delivery(body)
            self.assertTrue(result["static_pass"], result)

    def test_invisible_internal_notes_and_comments_are_not_captions(self):
        notes = '<!-- AICost GPT-image-2 AI生成 TODO access_token=synthetic-secret --><div hidden>AICost AI生成 TODO</div><p style="display:none">GPT-image-2 AI生成</p><template>示意图仅供参考</template><span style="visibility:hidden">AI生成</span>'
        result = delivery.check_delivery(article() + notes)
        self.assertTrue(result["static_pass"], result)
        self.assertNotIn("synthetic-secret", json.dumps(result))

    def test_scripts_and_interactive_content_fail(self):
        for markup in ['<script>void 0</script>', '<button>复制全文</button>', '<form><input></form>', '<iframe src="https://example.org"></iframe>', '<details><summary>展开</summary>内容</details>']:
            self.reject(article() + markup, "interactive_content")
        for markup in ['<p onclick="void 0">正文</p>', '<div contenteditable>正文</div>']:
            self.reject(article() + markup, "interactive_attribute")
        self.reject(article() + '<a href="javascript:void(0)">复制全文</a>', "active_url")
        self.reject(article() + '<div class="copy-toolbar">复制全文</div>', "copy_toolbar")
        self.reject(article() + '<div role="toolbar">复制全文</div>', "copy_toolbar")
        self.reject(article() + '<div id="copy-tools">复制全文</div>', "copy_toolbar")

    def test_visible_placeholders_are_hard_failures(self):
        for text in ["TODO", "待补充", "在这里写正文", "图为某某", "封面图注", "占位图", "{{文章内容}}"]:
            self.reject(article() + "<p>" + text + "</p>", "visible_placeholder")
        self.reject(article(image(alt="占位图")), "image_placeholder")
        self.reject("<!--只有内部注释-->", "empty_visible_article")

    def test_noninline_and_redirect_risks(self):
        self.reject(article() + "<style>p{color:red}</style>", "noninline_styles")
        self.reject(article() + '<meta http-equiv="refresh" content="0">', "document_redirect_or_base")
        self.reject(article() + '<base href="https://example.org">', "document_redirect_or_base")

    def test_manifest_matching_records_does_not_claim_live_verification(self):
        result = delivery.check_delivery(article(), {"images": [record()]})
        self.assertTrue(result["static_pass"], result)
        self.assertEqual(result["image_count"], 1)
        self.assertEqual(result["image_evidence"], "provided_records_checked_not_independently_verified")
        self.assertIs(result["ready_to_publish"], False)
        self.assertTrue(any("真实性" in item for item in result["pending"]))
        self.assertEqual(result["wechat_status"], "pending")
        # 不要求微信转码前后哈希相等，不把别人的成功记录当本次发布验收。
        changed_hash = record(source_sha256="a" * 64, transferred_sha256="b" * 64)
        self.assertTrue(delivery.check_delivery(article(), {"images": [changed_hash]})["static_pass"])

    def test_manifest_count_order_and_alt_must_match(self):
        body = "<p>正文。</p>" + image() + image(URL2, "另一个功能入口")
        correct = [record(), record(URL2, "另一个功能入口")]
        self.assertTrue(delivery.check_delivery(body, {"images": correct})["static_pass"])
        for records, code in [([correct[0]], "manifest_image_count_mismatch"), (correct[::-1], "manifest_order_url_or_alt_mismatch"), ([record(alt="错图注"), correct[1]], "manifest_order_url_or_alt_mismatch")]:
            result = delivery.check_delivery(body, {"images": records})
            self.assertFalse(result["static_pass"])
            self.assertIn(code, self.codes(result))

    def test_incomplete_manifest_never_proves_image_bytes(self):
        for changes in [{"http_status": 404}, {"verify": False}, {"load": False}, {"visual_match": False}, {"width": 1}, {"height": 1}, {"width": True}, {"verify": "true"}, {"width": float("inf")}, {"width": 1.5}]:
            result = delivery.check_delivery(article(), {"images": [record(**changes)]})
            self.assertIn("incomplete_image_verification_record", self.codes(result))
        for manifest, code in [({}, "invalid_image_manifest"), ({"images": {}}, "invalid_image_manifest"), ({"images": [None]}, "invalid_image_record")]:
            self.assertIn(code, self.codes(delivery.check_delivery(article(), manifest)))

    def test_no_fixed_image_quota(self):
        self.assertTrue(delivery.check_delivery("<p>这是完整的正文论证。</p>")["static_pass"])
        result = delivery.check_delivery("<p>正文。</p>" + image() * 70)
        self.assertTrue(result["static_pass"])
        self.assertEqual(result["image_count"], 70)
        self.assertIs(result["ready_to_publish"], False)

    def test_cli_json_failures_and_input_errors(self):
        source = fixture("delivery-official.html", article())
        result = cli("check_delivery", source, "--json")
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertTrue(report["static_pass"])
        self.assertIs(report["ready_to_publish"], False)
        plain = cli("check_delivery", source)
        self.assertEqual(plain.returncode, 0)
        self.assertIn("微信粘贴保存待核验", plain.stdout)
        self.assertIn("ready_to_publish: false", plain.stdout)
        failure = cli("check_delivery", fixture("delivery-data.html", article(image("data:image/png;base64,YQ=="))), "--json")
        self.assertEqual(failure.returncode, 1)
        self.assertFalse(json.loads(failure.stdout)["static_pass"])
        for args in [(), (FIX / "missing",), (source, "--image-manifest", fixture("invalid-manifest.json", "not JSON")), (source, "--image-manifest", fixture("null-manifest.json", "null"))]:
            self.assertEqual(cli("check_delivery", *args).returncode, 2)
        manifest = fixture("image-manifest.json", json.dumps({"images": [record()]}))
        self.assertEqual(cli("check_delivery", source, "--image-manifest", manifest, "--json").returncode, 0)
        self.assertEqual(cli("check_delivery", "--help").returncode, 0)


class RuleDocuments(unittest.TestCase):
    def test_default_scope_and_priority_order(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertLess(skill.index("## 先落实可复制粘贴交付"), skill.index("> **作者资料门禁"))
        self.assertIn("纯技能维护、规则同步、脚本测试不涉及作者新事实时", skill)
        self.assertIn("仅对创作、改稿、加图等文章工作适用", skill)
        for name in ["SKILL.md", "references/images.md", "references/writing-guide.md"]:
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("2000–30000", text)
            self.assertIn("AI图可为0", text)
            for obsolete in ["2–4.5万字≥40", "1万字以内≥24", "默认2.5–3.5万", "中文≥20000", "≤45000字", "至少4张", "每章至少3张", "每章至少2张"]:
                self.assertNotIn(obsolete, text)

    def test_components_have_purposes_without_frequency_quotas(self):
        guide = (ROOT / "references/writing-guide.md").read_text(encoding="utf-8")
        table = guide[guide.index("### 组件清单"):guide.index("### 正文内联色彩手法详解")]
        self.assertIn("| 组件 | 用途 |", table)
        self.assertNotIn("使用频率", table)
        self.assertNotRegex(table, r"(?:每章|全文)\d+(?:[–—-]\d+)?(?:个|次|组)")
        self.assertEqual(sum(line.startswith("| ") for line in table.splitlines()), 23)
        self.assertIn("每个正文段落至少使用以下一种手法", guide)

    def test_functional_label_colors_and_actual_image_count(self):
        guide = (ROOT / "references/writing-guide.md").read_text(encoding="utf-8")
        color_note = guide[guide.index("蓝/绿/橙/红/紫五个功能标签色是固定的"):]
        for phrase in ["蓝=冷静/背景", "绿=增长/积极", "橙=转折/注意", "红=风险/反方", "紫=延伸", "根据内容自定义2–4字"]:
            self.assertIn(phrase, color_note)
        self.assertNotIn('用于"定义/解析/影响/警示/延伸"', color_note)
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("70张", skill)
        self.assertIn("按本次终稿实际总数逐图核验", skill)

    def test_net_body_and_copy_acceptance_limits_are_explicit(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for phrase in ["全HTML总数不能代替净正文达标", "不取区间中间值", "禁止凑字数", "实体手机", "旧草稿", "contenteditable", "大于1", "verify", "load", "不得自动正式发布", "先取得已核验官方正文URL"]:
            self.assertIn(phrase, skill)
        self.assertNotIn("Word/WPS", (ROOT / "scripts/word_count.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
