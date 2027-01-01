import logging
import time
from typing import List, Tuple

from mev_inspect.arbitrages import _get_shortest_route, get_arbitrages
from mev_inspect.classifiers.specs.uniswap import (
    UNISWAP_V2_PAIR_ABI_NAME,
    UNISWAP_V3_POOL_ABI_NAME,
)
from mev_inspect.schemas.swaps import Swap
from mev_inspect.schemas.traces import Protocol


def test_two_pool_arbitrage(get_transaction_hashes, get_addresses):
    block_number = 123
    [transaction_hash] = get_transaction_hashes(1)

    [
        account_address,
        first_pool_address,
        second_pool_address,
        unrelated_pool_address,
        first_token_address,
        second_token_address,
        third_token_address,
    ] = get_addresses(7)

    first_token_in_amount = 10
    first_token_out_amount = 11
    second_token_amount = 15
    transaction_position = 0

    arb_swaps = [
        Swap(
            abi_name=UNISWAP_V2_PAIR_ABI_NAME,
            transaction_hash=transaction_hash,
            transaction_position=transaction_position,
            block_number=block_number,
            trace_address=[0],
            contract_address=first_pool_address,
            protocol=Protocol.uniswap_v2,
            from_address=account_address,
            to_address=second_pool_address,
            token_in_address=first_token_address,
            token_in_amount=first_token_in_amount,
            token_out_address=second_token_address,
            token_out_amount=second_token_amount,
        ),
        Swap(
            abi_name=UNISWAP_V3_POOL_ABI_NAME,
            transaction_hash=transaction_hash,
            transaction_position=transaction_position,
            block_number=block_number,
            trace_address=[1],
            protocol=Protocol.uniswap_v3,
            contract_address=second_pool_address,
            from_address=first_pool_address,
            to_address=account_address,
            token_in_address=second_token_address,
            token_in_amount=second_token_amount,
            token_out_address=first_token_address,
            token_out_amount=first_token_out_amount,
        ),
    ]

    unrelated_swap = Swap(
        abi_name=UNISWAP_V3_POOL_ABI_NAME,
        transaction_hash=transaction_hash,
        transaction_position=transaction_position,
        protocol=Protocol.uniswap_v3,
        block_number=block_number,
        trace_address=[2, 0],
        contract_address=unrelated_pool_address,
        from_address=account_address,
        to_address=account_address,
        token_in_address=second_token_address,
        token_in_amount=first_token_in_amount,
        token_out_address=third_token_address,
        token_out_amount=first_token_out_amount,
    )

    swaps = [
        unrelated_swap,
        *arb_swaps,
    ]

    arbitrages = get_arbitrages(swaps)

    assert len(arbitrages) == 1

    arbitrage = arbitrages[0]

    assert arbitrage.swaps == arb_swaps
    assert arbitrage.account_address == account_address
    assert arbitrage.profit_token_address == first_token_address
    assert arbitrage.start_amount == first_token_in_amount
    assert arbitrage.end_amount == first_token_out_amount
    assert arbitrage.profit_amount == first_token_out_amount - first_token_in_amount


def test_three_pool_arbitrage(get_transaction_hashes, get_addresses):
    block_number = 123
    [transaction_hash] = get_transaction_hashes(1)

    [
        account_address,
        first_pool_address,
        second_pool_address,
        third_pool_address,
        first_token_address,
        second_token_address,
        third_token_address,
    ] = get_addresses(7)

    first_token_in_amount = 10
    first_token_out_amount = 11
    second_token_amount = 15
    third_token_amount = 40
    transaction_position = 0

    swaps = [
        Swap(
            abi_name=UNISWAP_V2_PAIR_ABI_NAME,
            transaction_hash=transaction_hash,
            transaction_position=transaction_position,
            protocol=Protocol.uniswap_v2,
            block_number=block_number,
            trace_address=[0],
            contract_address=first_pool_address,
            from_address=account_address,
            to_address=second_pool_address,
            token_in_address=first_token_address,
            token_in_amount=first_token_in_amount,
            token_out_address=second_token_address,
            token_out_amount=second_token_amount,
        ),
        Swap(
            abi_name=UNISWAP_V3_POOL_ABI_NAME,
            transaction_hash=transaction_hash,
            transaction_position=transaction_position,
            protocol=Protocol.uniswap_v3,
            block_number=block_number,
            trace_address=[1],
            contract_address=second_pool_address,
            from_address=first_pool_address,
            to_address=third_pool_address,
            token_in_address=second_token_address,
            token_in_amount=second_token_amount,
            token_out_address=third_token_address,
            token_out_amount=third_token_amount,
        ),
        Swap(
            abi_name=UNISWAP_V3_POOL_ABI_NAME,
            transaction_hash=transaction_hash,
            transaction_position=transaction_position,
            protocol=Protocol.uniswap_v3,
            block_number=block_number,
            trace_address=[2],
            contract_address=third_pool_address,
            from_address=second_pool_address,
            to_address=account_address,
            token_in_address=third_token_address,
            token_in_amount=third_token_amount,
            token_out_address=first_token_address,
            token_out_amount=first_token_out_amount,
        ),
    ]

    arbitrages = get_arbitrages(swaps)

    assert len(arbitrages) == 1

    arbitrage = arbitrages[0]

    assert arbitrage.swaps == swaps
    assert arbitrage.account_address == account_address
    assert arbitrage.profit_token_address == first_token_address
    assert arbitrage.start_amount == first_token_in_amount
    assert arbitrage.end_amount == first_token_out_amount
    assert arbitrage.profit_amount == first_token_out_amount - first_token_in_amount


def test_get_shortest_route():
    # A -> B, B -> A
    start_swap = create_generic_swap("0xa", "0xb")
    end_swap = create_generic_swap("0xb", "0xa")
    shortest_route = _get_shortest_route(start_swap, [end_swap], [])
    assert shortest_route is not None
    assert len(shortest_route) == 2

    # A->B, B->C, C->A
    start_swap = create_generic_swap("0xa", "0xb")
    other_swaps = [create_generic_swap("0xb", "0xc")]
    end_swap = create_generic_swap("0xc", "0xa")
    shortest_route = _get_shortest_route(start_swap, [end_swap], other_swaps)
    assert shortest_route is not None
    assert len(shortest_route) == 3

    # A->B, B->C, C->A + A->D
    other_swaps.append(create_generic_swap("0xa", "0xd"))
    shortest_route = _get_shortest_route(start_swap, [end_swap], other_swaps)
    assert shortest_route is not None
    assert len(shortest_route) == 3

    # A->B, B->C, C->A + A->D B->E
    other_swaps.append(create_generic_swap("0xb", "0xe"))
    shortest_route = _get_shortest_route(start_swap, [end_swap], other_swaps)
    assert shortest_route is not None
    assert len(shortest_route) == 3

    # A->B, B->A, B->C, C->A
    other_swaps = [create_generic_swap("0xb", "0xa"), create_generic_swap("0xb", "0xc")]
    actual_shortest_route = _get_shortest_route(start_swap, [end_swap], other_swaps)
    expected_shortest_route = [("0xa", "0xb"), ("0xb", "0xc"), ("0xc", "0xa")]

    assert actual_shortest_route is not None
    _assert_route_tokens_equal(actual_shortest_route, expected_shortest_route)

    # A->B, B->C, C->D, D->A, B->D
    end_swap = create_generic_swap("0xd", "0xa")
    other_swaps = [
        create_generic_swap("0xb", "0xc"),
        create_generic_swap("0xc", "0xd"),
        create_generic_swap("0xb", "0xd"),
    ]
    expected_shortest_route = [("0xa", "0xb"), ("0xb", "0xd"), ("0xd", "0xa")]
    actual_shortest_route = _get_shortest_route(start_swap, [end_swap], other_swaps)

    assert actual_shortest_route is not None
    _assert_route_tokens_equal(actual_shortest_route, expected_shortest_route)


def test_route_search_is_bounded_by_default_max_route_length():
    # Chain s0 (t0->t1), middles (t1->t2 ... ), end (t_last->t0). Every hop matches.
    def build_chain(route_length: int) -> Tuple[Swap, List[Swap], Swap]:
        tokens = [f"0xt{index}" for index in range(route_length)]
        hops = [
            create_pool_swap(
                f"0xpool{index}", tokens[index], tokens[(index + 1) % route_length]
            )
            for index in range(route_length)
        ]
        return hops[0], hops[1:-1], hops[-1]

    start_swap, middle_swaps, end_swap = build_chain(route_length=10)
    assert _get_shortest_route(start_swap, [end_swap], middle_swaps) is None

    unbounded_route = _get_shortest_route(
        start_swap, [end_swap], middle_swaps, max_route_length=None
    )
    assert unbounded_route is not None
    assert len(unbounded_route) == 10

    start_swap, middle_swaps, end_swap = build_chain(route_length=8)
    bounded_route = _get_shortest_route(start_swap, [end_swap], middle_swaps)
    assert bounded_route is not None
    assert len(bounded_route) == 8


def test_get_arbitrages_returns_quickly_on_dense_swap_graph(caplog):
    # The start swap can never close: its end's amount never matches. Depth 8 alone still
    # leaves 60^6 orderings of the middle swaps; the step budget is what makes this return.
    start_swap = create_pool_swap(
        "0xpool_start", "0xx", "0xt", from_address="0xbot", to_address="0xpool_user"
    )
    unreachable_end_swap = create_pool_swap(
        "0xpool_end",
        "0xt",
        "0xx",
        token_in_amount=10**18,
        from_address="0xbot",
        to_address="0xbot",
    )
    middle_swaps = [
        create_pool_swap(f"0xpool_{index}", "0xt", "0xt") for index in range(60)
    ]
    swaps = [start_swap, unreachable_end_swap] + middle_swaps
    for swap in swaps:
        swap.transaction_hash = "0xdense"

    started_at = time.monotonic()
    with caplog.at_level(logging.WARNING, logger="mev_inspect.arbitrages"):
        arbitrages = get_arbitrages(swaps)
    elapsed_seconds = time.monotonic() - started_at

    assert elapsed_seconds < 5
    assert arbitrages == []
    assert "0xdense" in caplog.text
    assert "62 in transaction" in caplog.text
    assert "may be incomplete" in caplog.text


def create_pool_swap(
    contract_address: str,
    token_in_address: str,
    token_out_address: str,
    token_in_amount: int = 1,
    from_address: str = "0xpool_user",
    to_address: str = "0xpool_user",
) -> Swap:
    return Swap(
        abi_name=UNISWAP_V3_POOL_ABI_NAME,
        transaction_hash="0xfake",
        transaction_position=0,
        protocol=Protocol.uniswap_v2,
        block_number=0,
        trace_address=[],
        contract_address=contract_address,
        from_address=from_address,
        to_address=to_address,
        token_in_address=token_in_address,
        token_in_amount=token_in_amount,
        token_out_address=token_out_address,
        token_out_amount=1,
    )


def _assert_route_tokens_equal(
    route: List[Swap],
    expected_token_in_out_pairs: List[Tuple[str, str]],
) -> None:
    assert len(route) == len(expected_token_in_out_pairs)

    for i, [expected_token_in, expected_token_out] in enumerate(
        expected_token_in_out_pairs
    ):
        assert expected_token_in == route[i].token_in_address
        assert expected_token_out == route[i].token_out_address


def create_generic_swap(
    tok_a: str = "0xa",
    tok_b: str = "0xb",
    amount_a_in: int = 1,
    amount_b_out: int = 1,
    trace_address: List[int] = [],
):
    return Swap(
        abi_name=UNISWAP_V3_POOL_ABI_NAME,
        transaction_hash="0xfake",
        transaction_position=0,
        protocol=Protocol.uniswap_v2,
        block_number=0,
        trace_address=trace_address,
        contract_address="0xfake",
        from_address="0xfake",
        to_address="0xfake",
        token_in_address=tok_a,
        token_in_amount=amount_a_in,
        token_out_address=tok_b,
        token_out_amount=amount_b_out,
    )


def test_get_arbitrages_returns_quickly_with_hundreds_of_swaps_and_ends():
    # Block 28448593 shape: hundreds of swaps in one transaction, many candidate ends.
    swaps = [
        create_pool_swap(
            "0xpool_start", "0xx", "0xt", from_address="0xbot", to_address="0xpool_user"
        )
    ]
    swaps += [
        create_pool_swap(
            f"0xpool_end_{index}",
            "0xt",
            "0xx",
            token_in_amount=10**18,
            from_address="0xbot",
            to_address="0xbot",
        )
        for index in range(100)
    ]
    swaps += [create_pool_swap(f"0xpool_{index}", "0xt", "0xt") for index in range(300)]
    for swap in swaps:
        swap.transaction_hash = "0xbig"

    started_at = time.monotonic()
    get_arbitrages(swaps)
    assert time.monotonic() - started_at < 10
