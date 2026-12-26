// SPDX-License-Identifier: Apache-2.0

//! Core level parameters whose names look like constants must survive a round trip.

#[path = "common/judged.rs"]
mod judged;

use antt_terms::{Globals, StackBudget};
use antt_text::copy::Copier;
use antt_text::print::Printer;
use antt_text::show::layout;
use antt_text::{Session, door};

fn checked(levels: &str, ty: &str) -> Session {
    let source = format!("keep {{{levels}}} : {ty}\nkeep = λ A B. A\n");
    let mut session = Session::with_globals(judged::judged(Globals::on(StackBudget::UNLIMITED)));
    session.load(&source).expect("well-typed core definition");
    session
}

fn round_trip(levels: &str, ty: &str) {
    let session = checked(levels, ty);
    let globals = session.globals();
    let def = globals.def(globals.lookup("keep").unwrap()).unwrap();
    let stack = StackBudget::UNLIMITED;
    let printed = Printer::of(globals, stack)
        .with_level_names(def.level_names.to_vec())
        .term(&[], def.ty);
    assert_eq!(printed, ty);

    let copy = Copier::of(globals, stack)
        .with_level_names(def.level_names.to_vec())
        .term(&[], def.ty);
    let text = layout(&copy, None, None);
    // A missing quote can still leave a well-typed definition at a fixed universe.
    let reread = checked(levels, &text);
    assert_eq!(reread.type_of("keep", stack).unwrap(), printed);
    assert_eq!(text, printed);
}

#[test]
fn a_numeric_name_and_the_same_constant_are_distinct() {
    round_trip(r#""0""#, r#"Type "0" → Type 0 → Type "0""#);
}

#[test]
fn ordinary_names_can_contain_digits() {
    round_trip("u2", "Type u2 → Type 0 → Type u2");
}

#[test]
fn only_the_numeric_name_is_quoted() {
    round_trip(r#"u "12""#, r#"Type u → Type "12" → Type u"#);
}

#[test]
fn an_already_written_level_can_be_a_constant() {
    let session = checked("u", "Type u → Type 0 → Type u");
    let globals = session.globals();
    let def = globals.def(globals.lookup("keep").unwrap()).unwrap();
    let copy = Copier::of(globals, StackBudget::UNLIMITED)
        .with_written_levels(vec!["1".into()])
        .term(&[], def.ty);
    assert_eq!(layout(&copy, None, None), "Type 1 → Type 0 → Type 1");
}
