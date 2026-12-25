//! The clocks compare.cinch reads around each timed call. It calls `rounds` by path through the
//! crates route, which links this crate, and with it the C symbols of `clocks`.
pub mod clocks;

/// The rounds a launch makes: `PORTBENCH_ROUNDS`, else `default`.
pub fn rounds(default: i64) -> i64 {
    clocks::portbench_rounds(default)
}
