//! The steps of a program in Rust. A step that fails doesn't stop the others.
#![allow(dead_code)]
use std::error::Error;
use std::process::Command;

pub type Any = Box<dyn Error + Send + Sync>;

/// An error of a command-line tool, or one that a step makes itself.
#[derive(Debug)]
pub struct Failed(pub String, pub String);

impl std::fmt::Display for Failed {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        f.write_str(&self.1)
    }
}

impl Error for Failed {}

pub fn begin(name: &str) {
    std::fs::write(std::env::var("STEP_FILE").expect("STEP_FILE"), name).expect("the step's file");
}

/// Prints how the step went. `code` finds the SQLSTATE in the library's own errors.
pub fn end(name: &str, done: Result<Vec<String>, Any>, code: fn(&Any) -> Option<String>) {
    match done {
        Ok(found) => {
            println!("step {name}: ok");
            found.iter().for_each(|line| println!("  {line}"));
        }
        Err(e) => {
            eprintln!("step {name}: {e:?}");
            let said = said(&*e).split_whitespace().collect::<Vec<_>>().join(" ");
            println!("step {name}: {} {}", state(&e, code), said.chars().take(300).collect::<String>());
        }
    }
}

pub fn state(e: &Any, code: fn(&Any) -> Option<String>) -> String {
    e.downcast_ref::<Failed>().map(|f| f.0.clone()).or_else(|| code(e)).unwrap_or("Error".into())
}

fn said(e: &dyn Error) -> String {
    e.source().map(said).unwrap_or_else(|| e.to_string())
}

/// Runs a command-line tool. Its own words go to stderr, because they hold times and versions.
pub fn tool(command: &str, args: &[&str]) -> Result<String, Any> {
    let run = Command::new(command).args(args).output()?;
    let (said, wrong) = (String::from_utf8_lossy(&run.stdout).into_owned(), String::from_utf8_lossy(&run.stderr).into_owned());
    eprintln!("$ {command} {}\n{said}\n{wrong}", args.join(" "));
    if run.status.success() {
        return Ok(said);
    }
    let last = wrong.lines().chain(said.lines()).find(|l| l.to_lowercase().contains("error") || l.starts_with("Failed")).unwrap_or("failed");
    Err(Box::new(Failed(format!("exit {}", run.status.code().unwrap_or(-1)), last.into())))
}
