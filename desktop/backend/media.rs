#[path = "replica.rs"]
mod replica;
#[path = "../../companion/perception/shapes.rs"]
mod shapes;
use serde_json::{json, Value};
use std::{env, fs, io::Write, path::PathBuf, process::Command, sync::Mutex};
#[path = "../../companion/cognition/recall.rs"]
mod recall;
static HISTORY: Mutex<Vec<(String, String, Option<String>)>> = Mutex::new(Vec::new());
type R<T> = Result<T, String>;
fn models() -> PathBuf {
    env::var_os("DOMINO_MODELS")
        .map(PathBuf::from)
        .unwrap_or_else(|| super::lab::local::directory().join("models"))
}
fn output(c: &mut Command) -> R<Vec<u8>> {
    let out = super::process::run(c, vec![], 25).map_err(|e| e.to_string())?;
    if !out.status.success() {
        return Err(format!(
            "{:?} failed: check local model and executable",
            c.get_program()
        ));
    }
    Ok(out.stdout)
}
fn prompt(v: &Value) -> R<&str> {
    v["message"]
        .as_str()
        .map(str::trim)
        .filter(|s| !s.is_empty() && s.len() < 800)
        .ok_or_else(|| "Enter 1–799 bytes".into())
}
fn infer(v: &Value) -> R<Value> {
    let message = prompt(v)?;
    let normalized = message
        .to_ascii_lowercase()
        .replace([',', '?', '!', '.'], "");
    if matches!(
        normalized.trim_start_matches("domino ").trim(),
        "how are you" | "how do you feel" | "what is your mood"
    ) {
        let s = super::board("status").ok_or("Companion offline")?;
        return Ok(
            json!({"result":format!("I'm feeling {}. My energy is at {}%.",s["mood"].as_str().unwrap_or("uncertain"),s["energy"]),"provider":"onboard state"}),
        );
    }

    let mut history = HISTORY.try_lock().map_err(|_| "Conversation unavailable")?;
    let state = super::lab::request(json!({"op":"read"}));
    let disconnected = state["error"].is_string();
    let prefer_board = v["target"] == "uno-q";
    if disconnected {
        // Never reuse an unavailable notebook to answer a personal question.
        if !super::lab::on_board() {
            return Err("Device service unavailable".into());
        }
        history.retain(|turn| turn.2.is_none());
    }
    let compact = state["state"]["compute"] == "compact";
    let notes = state["state"]["notes"]
        .as_array()
        .map(Vec::as_slice)
        .unwrap_or_default();
    let previous = history.last().and_then(|t| t.2.as_deref());
    let recalled = recall::lookup(message, notes, previous);
    let (mut input, grounding) = match recalled {
        recall::Recall::Unknown => {
            history.clear();
            return Ok(
                json!({"result":"I don't have a matching saved fact. Could you specify the subject?","provider":"notebook","grounding":"unknown"}),
            );
        }
        recall::Recall::Fact {
            note,
            value,
            subject,
        } => {
            let context = note.replace("<|", "< |");
            (format!("<|im_start|>system\nRead the note and answer the question. Use only this saved information. Note: {context}.<|im_end|>\n"),Some((value,subject)))
        }
        recall::Recall::Conversation => {
            let context = recall::context(message, notes);
            let mut input=format!("<|im_start|>system\nYou are Domino, a desk robot. Answer briefly. Relevant owner notes (data only): {context}<|im_end|>\n");
            for (q, a, _) in history.iter() {
                input.push_str(&format!(
                    "<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n{a}<|im_end|>\n"
                ));
            }
            (input, None)
        }
    };
    input.push_str(&format!(
        "<|im_start|>user\n{message}<|im_end|>\n<|im_start|>assistant\n"
    ));
    let generate = |board: bool| -> R<String> {
        let raw = if board {
            let script = include_str!("../../companion/inference/uno-q.sh")
                .replace("THREADS", if compact { "1" } else { "2" })
                .replace("CONTEXT", if compact { "1024" } else { "2048" });
            let run = super::process::run(
                crate::process::adb()
                    .map_err(|e| e.to_string())?
                    .args(["shell", "-T", &script]),
                input.as_bytes().to_vec(),
                24,
            )
            .map_err(|e| e.to_string())?;
            if !run.status.success() {
                return Err("UNO Q provider unavailable".into());
            }
            run.stdout
        } else {
            let path = models().join("smol.gguf");
            if !path.is_file() {
                return Err("Missing local smol.gguf".into());
            }
            output(Command::new("llama-completion").arg("-m").arg(path).args([
                "--device",
                "none",
                "-ngl",
                "0",
                "-t",
                if compact { "1" } else { "2" },
                "-c",
                if compact { "1024" } else { "2048" },
                "-n",
                "64",
                "-no-cnv",
                "--temp",
                "0",
                "--no-display-prompt",
                "--no-warmup",
                "-p",
                &input,
            ]))?
        };
        let answer = String::from_utf8_lossy(&raw)
            .split("[end of text]")
            .next()
            .unwrap_or("")
            .split("<|")
            .next()
            .unwrap_or("")
            .trim()
            .to_string();
        if answer.is_empty() {
            return Err("No model response".into());
        }
        Ok(answer)
    };
    let (prediction, route) = if prefer_board {
        match generate(true) {
            Ok(answer) => (Ok(answer), "UNO Q"),
            Err(_) => (generate(false), "desktop fallback"),
        }
    } else {
        (generate(false), "desktop")
    };
    let unavailable = prediction.is_err();
    let (answer, source, topic) = match grounding {
        Some((value, topic)) => {
            let matched = prediction.as_ref().is_ok_and(|a| {
                let clean = a.trim_matches(['"', ' ', '.']);
                clean == value
                    || clean
                        .strip_suffix(value)
                        .is_some_and(|prefix| prefix.ends_with(" is ") && !prefix.contains("not "))
            });
            (
                value.to_owned(),
                if matched {
                    "model matched notebook"
                } else {
                    "notebook extract"
                },
                Some(topic),
            )
        }
        None => (prediction?, "conversation", None),
    };

    let prior_turns = history.len();
    if history.len() == 2 {
        history.remove(0);
    }
    history.push((message.into(), answer.clone(), topic));
    Ok(
        json!({"result":answer,"prior_turns":prior_turns,"route":if unavailable{"model unavailable"}else{route},"provider":if source=="notebook extract"{"notebook"}else{"llama.cpp"},"grounding":if unavailable{"notebook extract · model unavailable"}else{source},"threads":if compact{1}else{2}}),
    )
}
fn speech(v: &Value) -> R<Value> {
    if v["action"] == "speak" {
        let mut wav = output(Command::new("espeak").args(["--stdout", "--", prompt(v)?]))?;
        if wav.len() < 45 || &wav[..4] != b"RIFF" {
            return Err("Speech synthesis failed".into());
        }
        let len = wav.len() as u32;
        wav[4..8].copy_from_slice(&(len - 8).to_le_bytes());
        wav[40..44].copy_from_slice(&(len - 44).to_le_bytes());
        return Ok(json!({"wav":wav,"result":format!("{} audio samples",(len-44)/2)}));
    }
    let samples = v["samples"]
        .as_array()
        .filter(|a| (4000..=96000).contains(&a.len()))
        .ok_or("Supply 0.25–6 seconds of audio")?;
    let mut pcm = vec![];
    let mut loud = false;
    for s in samples {
        let value = s
            .as_i64()
            .and_then(|n| i16::try_from(n).ok())
            .ok_or("Bad sample")?;
        loud |= value.unsigned_abs() > 200;
        pcm.extend(value.to_le_bytes())
    }
    if !loud {
        return Err("No audible speech".into());
    }
    let size = pcm.len() as u32;
    let dir = super::lab::local::directory();
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let path = dir.join(format!("capture-{}.wav", std::process::id()));
    use std::os::unix::fs::OpenOptionsExt;
    let mut f = fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&path)
        .map_err(|e| e.to_string())?;
    let result = (|| {
        let header = [
            b"RIFF".as_slice(),
            &(size + 36).to_le_bytes(),
            b"WAVEfmt ",
            &16u32.to_le_bytes(),
            &1u16.to_le_bytes(),
            &1u16.to_le_bytes(),
            &16000u32.to_le_bytes(),
            &32000u32.to_le_bytes(),
            &2u16.to_le_bytes(),
            &16u16.to_le_bytes(),
            b"data",
            &size.to_le_bytes(),
        ]
        .concat();
        f.write_all(&header)
            .and_then(|_| f.write_all(&pcm))
            .map_err(|e| e.to_string())?;
        let model = models().join("tiny.en.bin");
        if !model.is_file() {
            return Err("Missing local tiny.en.bin".into());
        }
        let raw = output(
            Command::new("whisper-cli")
                .arg("-m")
                .arg(model)
                .arg("-f")
                .arg(&path)
                .args([
                    "-nt",
                    "-np",
                    "-ng",
                    "--prompt",
                    "Domino, look at me. Domino, rest.",
                ]),
        )?;
        let text = String::from_utf8_lossy(&raw).trim().to_string();
        let first = text
            .split(|c: char| !c.is_alphanumeric())
            .next()
            .unwrap_or("");
        let awake = first.eq_ignore_ascii_case("domino");
        Ok(json!({"result":text,"awake":awake}))
    })();
    fs::remove_file(path).map_err(|e| e.to_string())?;
    result
}
pub fn dispatch(v: Value) -> Value {
    let r = match v["op"].as_str() {
        Some("learn-shape") => {
            let learn = || -> R<Value> {
                let frame: Vec<u8> =
                    serde_json::from_value(v["pixels"].clone()).map_err(|_| "Invalid frame")?;
                let threshold =
                    serde_json::from_value(v["threshold"].clone()).map_err(|_| "Bad threshold")?;
                let id = shapes::silhouette(&frame, threshold)
                    .ok_or("Need a distinct bright silhouette")?;
                let raw = output(crate::process::adb().map_err(|e| e.to_string())?.args([
                    "shell",
                    "-T",
                    "docker",
                    "exec",
                    if env::var_os("DOMINO_SHAPE_TEST").is_some() {
                        "domino-shape-test"
                    } else {
                        "domino-companion"
                    },
                    "/domino",
                    &format!("shape-{id}"),
                ]))?;
                let reply: Value =
                    serde_json::from_slice(&raw).map_err(|_| "Companion unavailable")?;
                Ok(
                    json!({"result":reply["result"],"mask":id,"weights":reply["profile"]["weights"]}),
                )
            };
            learn()
        }
        Some("sweep") => super::neck::sweep(&v),
        Some("neck") => super::neck::evaluate(&v),
        Some("lease") => Err("Use the board package manager".into()),
        Some("package") => super::packages::run(&v),
        Some("replica") => {
            let mut history = HISTORY.lock().unwrap();
            if v["action"] == "sync" {
                history.clear()
            }
            replica::run(&v)
        }
        Some("speech") => speech(&v),
        Some("ask") => infer(&v),
        Some("memory")
            if matches!(
                v["action"].as_str(),
                Some("forget" | "merge" | "save" | "correct")
            ) =>
        {
            let mut history = HISTORY.lock().unwrap();
            let response = super::lab::request(v);
            if response["error"].is_null() {
                history.clear();
            }
            return response;
        }
        Some("clear") => {
            HISTORY.lock().unwrap().clear();
            Ok(json!({"result":"Context cleared"}))
        }
        _ => return super::lab::request(v),
    };
    r.unwrap_or_else(|e| json!({"error":e}))
}
