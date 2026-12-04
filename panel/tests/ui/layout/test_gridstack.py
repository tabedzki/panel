import numpy as np
import pytest

pytest.importorskip("playwright")

from playwright.sync_api import expect

from panel import Column, Spacer
from panel.layout.gridstack import GridStack
from panel.tests.util import serve_component, wait_until

pytestmark = pytest.mark.ui

# (x, y, width, height, background) of each child; None skips the check
LAYOUT = [
    (0, None, 200, 600, 'rgb(255, 0, 0)'),
    (200, 0, 400, 200, 'rgb(0, 128, 0)'),
    (400, 200, 400, 200, 'rgb(255, 165, 0)'),
    (200, 400, 600, 200, 'rgb(0, 0, 255)'),
    (600, 0, 200, 200, 'rgb(128, 0, 128)'),
]

ADDED = (200, 200, 200, 200, 'rgb(0, 0, 0)')


def _populate(gspec):
    gspec[:,   0  ] = Spacer(styles=dict(background='red'))
    gspec[0,   1:3] = Spacer(styles=dict(background='green'))
    gspec[1,   2:4] = Spacer(styles=dict(background='orange'))
    gspec[2,   1:4] = Spacer(styles=dict(background='blue'))
    gspec[0:1, 3:4] = Spacer(styles=dict(background='purple'))


def _assert_layout(page, layout, width=800):
    # GridStack positions its items after they render, so a single read
    # can catch them before they reach their cells.
    grid = page.locator(".grid-stack").bounding_box()
    assert grid is not None
    assert np.isclose(grid['width'], width, atol=0.3)
    assert np.isclose(grid['height'], 600, atol=0.3)
    # Keyed by color since GridStack may reorder its items in the DOM
    boxes = dict(page.locator(".grid-stack > div > div > div").evaluate_all("""(els) => els.map((el) => {
        const r = el.getBoundingClientRect()
        return [getComputedStyle(el).backgroundColor, [r.x, r.y, r.width, r.height]]
    })"""))
    assert len(boxes) == len(layout)
    for x, y, width, height, background in layout:
        bx, by, bwidth, bheight = boxes[background]
        assert np.isclose(bx, x, atol=0.3)
        if y is not None:
            assert np.isclose(by, y, atol=0.3)
        assert np.isclose(bwidth, width, atol=0.3)
        assert np.isclose(bheight, height, atol=0.3)


def _check_gridstack(page, gspec):
    children = page.locator(".grid-stack > div > div > div")
    expect(children).to_have_count(5)
    wait_until(lambda: _assert_layout(page, LAYOUT), page)

    gspec[1, 1] = Spacer(styles=dict(background='black'))

    expect(children).to_have_count(6)
    wait_until(lambda: _assert_layout(page, [*LAYOUT, ADDED]), page)


def test_gridstack(page):
    gspec = GridStack(width=800, height=600, margin=0)
    _populate(gspec)

    serve_component(page, gspec)

    _check_gridstack(page, gspec)


def test_gridstack_stretch(page):
    gspec = GridStack(sizing_mode='stretch_both')
    column = Column(gspec, max_width=800, max_height=600)
    _populate(gspec)

    serve_component(page, column)

    _check_gridstack(page, gspec)


def _cells(gspec):
    # A cell spanning the grid is stored as None until the browser syncs it
    nrows = max(y1 or 0 for y0, x0, y1, x1 in gspec.objects)
    ncols = max(x1 or 0 for y0, x0, y1, x1 in gspec.objects)
    return {
        id(obj): (y0 or 0, x0 or 0, y1 or nrows, x1 or ncols)
        for (y0, x0, y1, x1), obj in gspec.objects.items()
    }


def test_gridstack_narrow_keeps_layout(page):
    # At 768 px or less gridstack.js would stack every item into one column,
    # where the grid's fixed row count makes them overlap.
    page.set_viewport_size({'width': 700, 'height': 800})
    gspec = GridStack(width=600, height=600, margin=0)
    _populate(gspec)
    cells = _cells(gspec)

    msgs, _ = serve_component(page, gspec)

    grid = page.locator(".grid-stack")
    expect(page.locator(".grid-stack > div > div > div")).to_have_count(5)
    assert grid.evaluate("el => el.gridstack.getColumn()") == 4
    wait_until(lambda: _assert_layout(page, [
        (x * 0.75, y, width * 0.75, height, background)
        for x, y, width, height, background in LAYOUT
    ], width=600), page)
    assert _cells(gspec) == cells
    assert not [msg for msg in msgs if msg.type == 'error']
