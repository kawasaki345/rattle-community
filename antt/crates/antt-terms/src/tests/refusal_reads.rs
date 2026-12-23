// Rattle Community
// SPDX-License-Identifier: Apache-2.0

use crate::globals::ItemRef;
use crate::syntax::{DataId, DefId};
use crate::trace::{Read, ReadKind, Trace};
use crate::{Error, ErrorKind};

fn read(n: u32) -> Read {
    Read::of(ItemRef::Def(DefId(n)), ReadKind::Interface)
}

fn refusal(reads: &[Read]) -> Error {
    Error::new(ErrorKind::CannotInfer, "first").having_read(Trace {
        reads: reads.to_vec(),
    })
}

fn replace(first: &[Read], later: &[Read]) -> Vec<Read> {
    let found = Error::new(ErrorKind::TypeMismatch, "later").having_read(Trace {
        reads: later.to_vec(),
    });
    let expected = found.to_string();
    let combined = refusal(first).as_found(found);
    assert_eq!(combined.kind, ErrorKind::TypeMismatch);
    assert_eq!(combined.to_string(), expected);
    combined.reads().reads.clone()
}

#[test]
fn overlapping_and_disjoint_reads_stay_in_first_read_order() {
    let [a, b, c] = [read(3), read(1), read(2)];
    assert_eq!(replace(&[a, b], &[b, c]), [a, b, c]);
    assert_eq!(replace(&[a], &[b, c]), [a, b, c]);
}

#[test]
fn identical_and_empty_traces() {
    let pair = [read(8), read(5)];
    assert!(replace(&[], &[]).is_empty());
    assert_eq!(replace(&pair, &[]), pair);
    assert_eq!(replace(&[], &pair), pair);
    assert_eq!(replace(&pair, &pair), pair);
}

#[test]
fn the_table_and_kind_are_part_of_a_read() {
    let interface = read(0);
    let body = Read::of(interface.item(), ReadKind::Body);
    let data = Read::of(ItemRef::Data(DataId(0)), ReadKind::Interface);
    assert_eq!(
        replace(&[interface, body], &[data, interface]),
        [interface, body, data]
    );
}

#[test]
fn repeating_a_replacement_keeps_the_first_occurrence() {
    let [a, b, c] = [read(7), read(9), read(4)];
    let first = refusal(&[a, b]).as_found(refusal(&[c, a]));
    assert_eq!(first.as_found(refusal(&[b])).reads().reads, [a, b, c]);
}
