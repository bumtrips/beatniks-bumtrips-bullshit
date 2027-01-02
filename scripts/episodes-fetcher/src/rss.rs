// rss.rs — minimal RSS/XML parser for Anchor.fm feeds.
//
// Extracts per-<item> fields: title, link, pubDate, duration, guid,
// description, enclosure (url + type), and itunes:image (href).

#[derive(Debug, Clone, PartialEq)]
pub struct Episode {
    pub title: String,
    pub link: String,
    pub pub_date: String,
    pub duration: String,
    pub guid: String,
    pub description: String,
    pub audio_url: String,
    pub audio_type: String,
    pub image_url: String,
}

pub fn parse(xml: &str) -> Vec<Episode> {
    let mut out = Vec::new();
    let mut start = 0usize;
    while let Some(rel) = find_after(xml, "<item>", start) {
        let item_start = rel;
        let item_end = match find_after(xml, "</item>", item_start) {
            Some(p) => p,
            None => break,
        };
        let block = &xml[item_start..item_end];
        let title = grab(block, "title").unwrap_or_else(|| "(untitled)".into());
        let link = grab(block, "link").unwrap_or_default();
        if title.is_empty() || link.is_empty() {
            start = item_end;
            continue;
        }
        let pub_date = grab(block, "pubDate").unwrap_or_default();
        let duration = grab_ns(block, "itunes:duration", "duration").unwrap_or_default();
        let guid = grab(block, "guid").unwrap_or_default();
        let description = grab(block, "description").unwrap_or_default();
        let audio_url = grab_attr(block, "enclosure", "url").unwrap_or_default();
        let audio_type = grab_attr(block, "enclosure", "type")
            .filter(|s| !s.is_empty())
            .unwrap_or_else(|| "audio/mpeg".into());
        let image_url = grab_attr(block, "itunes:image", "href").unwrap_or_default();
        out.push(Episode {
            title,
            link,
            pub_date,
            duration,
            guid,
            description,
            audio_url,
            audio_type,
            image_url,
        });
        start = item_end;
    }
    out
}

fn find_after(haystack: &str, needle: &str, from: usize) -> Option<usize> {
    haystack[from..]
        .find(needle)
        .map(|p| from + p + needle.len())
}

fn strip_cdata(s: &str) -> String {
    if let Some(start) = s.find("<![CDATA[") {
        if let Some(end) = s.find("]]>") {
            return s[start + 9..end].to_string();
        }
    }
    s.to_string()
}

fn decode_xml_entities(s: &str) -> String {
    if !s.contains('&') {
        return s.to_string();
    }
    s.replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", "\"")
        .replace("&apos;", "'")
        .replace("&#39;", "'")
        .replace("&amp;", "&")
}

fn grab(block: &str, tag: &str) -> Option<String> {
    let prefix = format!("<{tag}");
    let close = format!("</{tag}>");
    let mut search_from = 0;
    while let Some(rel) = block[search_from..].find(&prefix) {
        let open_pos = search_from + rel;
        let after_name = open_pos + prefix.len();
        let next_byte = block.as_bytes().get(after_name).copied();
        if matches!(
            next_byte,
            Some(b'>') | Some(b' ') | Some(b'\t') | Some(b'\n') | Some(b'\r')
        ) {
            let gt_rel = block[after_name..].find('>')?;
            let tag_end = after_name + gt_rel;
            if block.as_bytes().get(tag_end.saturating_sub(1)) == Some(&b'/') {
                return None;
            }
            let content_start = tag_end + 1;
            let close_pos = block[content_start..].find(&close)? + content_start;
            let raw = &block[content_start..close_pos];
            if raw.contains("<![CDATA[") {
                return Some(strip_cdata(raw).trim().to_string());
            }
            return Some(decode_xml_entities(raw).trim().to_string());
        }
        search_from = after_name;
    }
    None
}

fn grab_attr(block: &str, tag: &str, attr: &str) -> Option<String> {
    let prefix = format!("<{tag}");
    let mut search_from = 0;
    while let Some(rel) = block[search_from..].find(&prefix) {
        let open_pos = search_from + rel;
        let after_name = open_pos + prefix.len();
        let next_byte = block.as_bytes().get(after_name).copied();
        if matches!(next_byte, Some(b' ') | Some(b'\t') | Some(b'\n') | Some(b'\r')) {
            let gt_rel = block[after_name..].find('>')?;
            let attrs = &block[after_name..after_name + gt_rel];
            return extract_attr_value(attrs, attr);
        }
        search_from = after_name;
    }
    None
}

fn extract_attr_value(attrs: &str, attr: &str) -> Option<String> {
    let bytes = attrs.as_bytes();
    let mut pos = 0;
    while let Some(rel) = attrs[pos..].find(attr) {
        let start = pos + rel;
        let prev_ok = start == 0 || bytes[start - 1].is_ascii_whitespace();
        let after = start + attr.len();
        if prev_ok {
            let mut cur = after;
            while cur < bytes.len() && bytes[cur].is_ascii_whitespace() {
                cur += 1;
            }
            if cur < bytes.len() && bytes[cur] == b'=' {
                cur += 1;
                while cur < bytes.len() && bytes[cur].is_ascii_whitespace() {
                    cur += 1;
                }
                if cur < bytes.len() && (bytes[cur] == b'"' || bytes[cur] == b'\'') {
                    let quote = bytes[cur];
                    let val_start = cur + 1;
                    if let Some(val_end_rel) = attrs[val_start..].find(quote as char) {
                        let raw = attrs[val_start..val_start + val_end_rel].trim();
                        return Some(raw.replace("&amp;", "&"));
                    }
                }
            }
        }
        pos = after;
    }
    None
}

fn grab_ns(block: &str, primary: &str, fallback: &str) -> Option<String> {
    if let Some(v) = grab(block, primary) {
        return Some(v);
    }
    if primary != fallback {
        if let Some(v) = grab(block, fallback) {
            return Some(v);
        }
    }
    let needle = ":duration>";
    if let Some(p) = block.find(needle) {
        let after = p + needle.len();
        if let Some(rel_end) = block[after..].find("</") {
            return Some(block[after..after + rel_end].trim().to_string());
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_two_items() {
        let xml = r#"<rss><channel>
            <item><title>A</title><link>L1</link><pubDate>P1</pubDate>
              <itunes:duration>10</itunes:duration><guid>G1</guid></item>
            <item><title>B</title><link>L2</link><pubDate>P2</pubDate>
              <duration>20</duration><guid>G2</guid></item>
        </channel></rss>"#;
        let eps = parse(xml);
        assert_eq!(eps.len(), 2);
        assert_eq!(eps[0].title, "A");
        assert_eq!(eps[0].duration, "10");
        assert_eq!(eps[1].title, "B");
        assert_eq!(eps[1].duration, "20");
    }

    #[test]
    fn parses_attributed_guid_enclosure_image_and_cdata() {
        let xml = r#"<rss><channel>
            <item>
              <guidfoo>wrong</guidfoo>
              <title><![CDATA[Hello World]]></title>
              <description><![CDATA[<p>Line "one"</p>
<p>Line two &amp; more</p>]]></description>
              <link>https://podcasters.spotify.com/pod/show/x/episodes/y</link>
              <pubDate>Thu, 01 Oct 2026 08:10:59 GMT</pubDate>
              <itunes:duration>00:39:10</itunes:duration>
              <guid isPermaLink="false">abc-123-guid</guid>
              <enclosure data-url="nope" url="https://cdn.example.com/ep.m4a?a=1&amp;b=2" length="123" type="audio/x-m4a"/>
              <itunes:image href="https://cdn.example.com/cover.jpg"/>
            </item>
        </channel></rss>"#;
        let eps = parse(xml);
        assert_eq!(eps.len(), 1);
        assert_eq!(eps[0].title, "Hello World");
        assert_eq!(eps[0].guid, "abc-123-guid");
        assert_eq!(eps[0].audio_url, "https://cdn.example.com/ep.m4a?a=1&b=2");
        assert_eq!(eps[0].audio_type, "audio/x-m4a");
        assert_eq!(eps[0].image_url, "https://cdn.example.com/cover.jpg");
        assert!(eps[0].description.contains("Line \"one\""));
    }

    #[test]
    fn decodes_xml_entities_outside_cdata() {
        let xml = r#"<rss><channel>
            <item>
              <title>Rock &amp; Roll &#39;Live&#39; &quot;1&quot; &lt;2&gt; &apos;ok&apos;</title>
              <link>https://example.com/ep</link>
              <description><![CDATA[<p>Keep &amp; raw inside CDATA</p>]]></description>
            </item>
        </channel></rss>"#;
        let eps = parse(xml);
        assert_eq!(eps.len(), 1);
        assert_eq!(eps[0].title, "Rock & Roll 'Live' \"1\" <2> 'ok'");
        assert_eq!(eps[0].description, "<p>Keep &amp; raw inside CDATA</p>");
    }
}
