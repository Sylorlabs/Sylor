#!/usr/bin/env bash
# Complete Apple Silicon correctness gate. Performance comparisons have
# separate predeclared trial counts and should run on an idle machine.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
export ZNC=${ZNC:-"$root/archimedes-macos-arm64"}
case "$ZNC" in /*) ;; *) ZNC="$PWD/$ZNC" ;; esac
if [[ $(uname -s) != Darwin || $(uname -m) != arm64 || ! -x "$ZNC" ]]; then
    echo 'This gate requires Apple Silicon macOS and a native Archimedes compiler. Set ZNC to its path.' >&2
    exit 2
fi
cd "$root"
ulimit -c 0
umask 077
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-2027-gates.XXXXXX")
trap 'exit 130' HUP INT TERM
"$ZNC" --version
shasum -a 256 "$ZNC"
suites=(
    2027_edition archimedes_frontend prepare analyzer analyzer_locations ownership_locations native_io_borrow leaf_nonretaining parser_token_backing typed_lookup param_contracts borrow_callers owner_summary_fixpoint concat_ownership
    resource_contract_syntax resource_affine callback_borrow
    v2_edition v2_edition_diagnostics v2_effect_adversarial effect_witness
    v2_aggregate_provenance v2_try_borrow typed_authority semantics
    decimal inferred_decimal exact_script_helpers exact_script_guards exact_control exact_join exact_range_helper exact_series exact_runtime_series exact_wide_series exact_whole inferred_mixed decimal_digits numeric_runtime_embed archimedes_decimal_flow archimedes_decimal_bounds archimedes_layout numeric_slice_alloc record_slices native_precision native_scalar_fallthrough unsigned_word native_unsigned_print native_raw_stride archimedes_numeric
    archimedes_records archimedes_text archimedes_text_oracle archimedes_defer owner_exits owned_scalar_projection x86_2027_layout x86_decimal x86_index x86_builder_memory x86_static_pie x86_capture_copy
    arm64_decl_index aarch64_layout_memo source_origins vector_lifetimes archimedes_modes archimedes_zero_fill macho_debug_writer
    abyte aloop aloop_bias aloop_math acall alibcall afields adivide areach areduce adot adot_slices adot_int_slices adot_dyadic amap amap_locals
    archimedes_outputs macos_checked_safety macos_heap_provenance macos_hot_reload
    script27 script_range script_range_sum archimedes_range_sum archimedes_constant_range archimedes_range_seed script_init script_frontend script_cli script_allocator_policy script_lazy_arena resource_embed
    script_allocation_accounting script_process_boundary process_platform native_file_io native_output_publication
    manifest_diagnostic package_resolution foreground_cache_integration
    archimedes_nearest archimedes_policy archimedes_history archimedes_settings
    archimedes_device archimedes_adapt optimizer_demo archimedes_universal launch_process universal_launch universal_options universal_slices universal_profiles universal_math portable_meter universal_std_range universal_std_utf8
    native_wasm archimedes_universal_wasm hostbridge_scalar hostbridge archimedes_study archimedes_contest macos_devkit
)
if [[ $# -gt 0 ]]; then
    subset=()
    for selected in "$@"; do
        accepted=no
        for suite in "${suites[@]}"; do
            if [[ $suite = "$selected" ]]; then accepted=yes; break; fi
        done
        if [[ $accepted != yes ]]; then
            echo "Unknown Sylor 2027 suite $selected" >&2
            exit 2
        fi
        subset+=("$selected")
    done
    suites=("${subset[@]}")
fi
total=0
failed=0
for suite in "${suites[@]}"; do
    total=$((total + 1))
    log="$work/$suite.log"
    printf '[%2d/%2d] %-34s ' "$total" "${#suites[@]}" "$suite"
    # Each comparison has a different parent revision. Do not silently
    # apply one inherited baseline to unrelated differential checks.
    case "$suite" in
        alibcall) reference=${SYLOR_BEFORE_LIBRARY_LOOPS:-} ;;
        amap) reference=${SYLOR_BEFORE_ORDERED_MAP:-} ;;
        x86_index) reference=${SYLOR_BEFORE_X86_INDEX:-} ;;
        x86_builder_memory) reference=${SYLOR_BEFORE_X86_BUILDER:-} ;;
        numeric_runtime_embed) reference=${SYLOR_BEFORE_NUMERIC_EMBED:-} ;;
        prepare) reference=${SYLOR_BEFORE_PREPARATION:-} ;;
        *) reference= ;;
    esac
    if PROCESS_TEST_CLI="$ZNC" BASE_ZNC="$reference" bash "tests/run_$suite.sh" >"$log" 2>&1; then
        echo PASS
    else
        status=$?
        echo "FAIL ($status)"
        tail -10 "$log" >&2
        failed=$((failed + 1))
    fi
done
echo "Sylor 2027 passed $((total - failed)) of $total suites"
if [[ "$failed" -ne 0 || ${SYLOR_KEEP_LOGS:-0} == 1 ]]; then
    echo "Logs kept in $work"
else
    rm -rf "$work"
fi
[[ "$failed" -eq 0 ]]
