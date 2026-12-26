// Match explicit notebook relationships before asking a small model to
// extract an answer. History only supplies a subject, never a stored value.
use serde_json::Value;
pub enum Recall<'a> {
    Fact {
        note: &'a str,
        value: &'a str,
        subject: String,
    },
    Unknown,
    Conversation,
}
fn terms(text: &str) -> Vec<String> {
    text.split(|c: char| !c.is_alphanumeric())
        .filter(|s| !s.is_empty())
        .map(str::to_lowercase)
        .collect()
}
fn subject(words: &[String]) -> Vec<String> {
    words
        .iter()
        .filter(|s| {
            !matches!(
                s.as_str(),
                "a" | "an"
                    | "the"
                    | "s"
                    | "my"
                    | "our"
                    | "is"
                    | "was"
                    | "are"
                    | "of"
                    | "do"
                    | "did"
                    | "i"
                    | "you"
                    | "its"
                    | "it"
                    | "that"
                    | "what"
                    | "which"
                    | "who"
                    | "how"
                    | "does"
                    | "name"
                    | "named"
                    | "call"
                    | "called"
                    | "go"
                    | "by"
                    | "again"
                    | "remind"
                    | "me"
                    | "tell"
                    | "please"
                    | "remember"
                    | "can"
                    | "domino"
                    | "and"
                    | "now"
                    | "repeat"
                    | "for"
            )
        })
        .cloned()
        .collect()
}
fn fact(text: &str) -> Option<(Vec<String>, bool, &str)> {
    let lower = text.to_ascii_lowercase();
    for delimiter in [
        " is named ",
        " is called ",
        " goes by ",
        " is now ",
        " is ",
        ": ",
        " = ",
    ] {
        let Some((label, _)) = lower.split_once(delimiter) else {
            continue;
        };
        let value = text[label.len() + delimiter.len()..]
            .trim()
            .trim_end_matches('.');
        let keys = terms(label);
        let naming = matches!(delimiter, " is named " | " is called " | " goes by ")
            || keys.iter().any(|x| x == "name");
        if !value.is_empty() {
            return Some((subject(&keys), naming, value));
        }
    }
    None
}
pub fn lookup<'a>(query: &str, notes: &'a [Value], previous: Option<&str>) -> Recall<'a> {
    let words = terms(query);
    if words.first().is_some_and(|word| word == "remember") && !query.ends_with('?') {
        return Recall::Conversation;
    }
    let has = |key: &str| words.iter().any(|w| w == key);
    let naming = ["name", "named", "call", "called"].iter().any(|w| has(w));
    let follow = has("it") || has("its") || has("again") || has("repeat");
    let mut keys = subject(&words);
    if keys.is_empty() && follow {
        if let Some(last) = previous {
            keys = terms(last);
        }
    }
    let personal = has("my") || has("our") || has("remember") || has("remind");
    let question = [
        "what", "which", "who", "remind", "tell", "remember", "repeat",
    ]
    .iter()
    .any(|w| has(w))
        || query.ends_with('?');
    if !question || (!naming && !personal && !(follow && previous.is_some())) {
        return Recall::Conversation;
    }
    if has("your") && !personal || has("how") && !naming && !has("remember") {
        return Recall::Conversation;
    }
    let mut ambiguous = false;
    let mut hit = None;
    for note in notes.iter().rev() {
        let Some(text) = note["text"].as_str() else {
            continue;
        };
        let Some((label, is_name, value)) = fact(text) else {
            continue;
        };
        if naming && !is_name || keys.is_empty() || !keys.iter().all(|k| label.contains(k)) {
            continue;
        }
        if label.len() == keys.len() {
            return Recall::Fact {
                note: text,
                value,
                subject: label.join(" "),
            };
        }
        if let Some((_, _, ref other)) = hit {
            if other != &label {
                ambiguous = true;
            }
        } else {
            hit = Some((text, value, label))
        }
    }
    if ambiguous {
        return Recall::Unknown;
    }
    if let Some((note, value, label)) = hit {
        return Recall::Fact {
            note,
            value,
            subject: label.join(" "),
        };
    }
    if naming
        || has("remember")
        || has("remind")
        || (personal && (has("what") || has("which") || has("who")))
        || (follow && previous.is_some())
    {
        Recall::Unknown
    } else {
        Recall::Conversation
    }
}

// Non-factual conversations can still use relevant free-form notes.
pub fn context(query: &str, notes: &[Value]) -> String {
    let keys = subject(&terms(query));
    let mut ranked = Vec::new();
    for note in notes.iter().rev() {
        let Some(text) = note["text"].as_str() else {
            continue;
        };
        let tokens = terms(text);
        let score = keys
            .iter()
            .filter(|w| w.chars().count() > 2 && tokens.contains(w))
            .count();
        if score != 0 {
            ranked.push((score, text))
        }
    }
    ranked.sort_by_key(|p| std::cmp::Reverse(p.0));
    ranked
        .iter()
        .take(3)
        .map(|p| p.1)
        .collect::<Vec<_>>()
        .join(" / ")
        .replace("<|", "< |")
        .chars()
        .take(400)
        .collect()
}
#[test]
fn ordinary_and_ambiguous() {
    use serde_json::json;
    let notes = [
        json!({"text":"Plant is named Sage"}),
        json!({"text":"Desk plant is named Juniper"}),
        json!({"text":"Kitchen plant is named Basil"}),
    ];
    let q = "What is my plant called?";
    assert!(matches!(
        lookup(q, &notes, None),
        Recall::Fact { value: "Sage", .. }
    ));
    assert!(matches!(lookup(q, &notes[1..], None), Recall::Unknown));
    for q in [
        "What is your name?",
        "How do I calibrate my servo?",
        "Can you help me repair my car?",
    ] {
        assert!(matches!(lookup(q, &notes, None), Recall::Conversation));
    }
}
