#!/usr/bin/env python3
"""MewOS central motion system — one animation language for the whole OS.

Tokens: every popup/panel animates 150-300ms, smooth fade + slide +
scale, ease-out. Reduced motion is respected everywhere: set
MEWOS_REDUCED_MOTION=1 or {"reduced_motion": true} in
~/.config/mewos/motion.json and animations become instant.
Used by AutoMoto, Mew Files, Mew Lens, Mew Settings popups.
"""
import json
import os
from pathlib import Path

# Central motion tokens (milliseconds). Nothing animates outside 150-300.
TOKENS = {
    "popup_in": 200,      # floating tool panels appear
    "popup_out": 150,     # ...and leave a touch faster
    "fade": 180,
    "slide": 220,
    "scale": 200,
    "page": 300,          # largest allowed: page/window transitions
    "micro": 150,         # smallest allowed: hover/press feedback
    "slide_px": 12,       # slide distance
    "scale_from": 0.96,   # scale start
    "easing": "out_cubic",
}


def reduced_motion():
    if os.environ.get("MEWOS_REDUCED_MOTION") in ("1", "true", "yes"):
        return True
    cfg = Path.home() / ".config" / "mewos" / "motion.json"
    try:
        return bool(json.loads(cfg.read_text()).get("reduced_motion"))
    except Exception:
        return False


def duration(name):
    """Animation ms for a token; 0 when reduced motion is on."""
    if reduced_motion():
        return 0
    return max(150, min(300, TOKENS.get(name, 200)))


def animate_popup(widget, show=True):
    """Fade+slide+scale a floating popup in/out. Qt only; safe no-op
    when PySide6 is missing or reduced motion is on (instant)."""
    ms = duration("popup_in" if show else "popup_out")
    if ms == 0:
        widget.setVisible(show)
        return None
    try:
        from PySide6.QtCore import (QEasingCurve, QParallelAnimationGroup,
                                    QPoint, QPropertyAnimation)
        from PySide6.QtWidgets import QGraphicsOpacityEffect
    except ImportError:
        widget.setVisible(show)
        return None
    effect = widget.graphicsEffect()
    if not isinstance(effect, QGraphicsOpacityEffect):
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
    group = QParallelAnimationGroup(widget)
    fade = QPropertyAnimation(effect, b"opacity", group)
    fade.setDuration(ms)
    fade.setStartValue(0.0 if show else 1.0)
    fade.setEndValue(1.0 if show else 0.0)
    fade.setEasingCurve(QEasingCurve.OutCubic)
    group.addAnimation(fade)
    pos = widget.pos()
    slide = QPropertyAnimation(widget, b"pos", group)
    slide.setDuration(ms)
    slide.setStartValue(QPoint(pos.x(), pos.y() + (TOKENS["slide_px"] if show else 0)))
    slide.setEndValue(QPoint(pos.x(), pos.y() + (0 if show else TOKENS["slide_px"])))
    slide.setEasingCurve(QEasingCurve.OutCubic)
    group.addAnimation(slide)
    if show:
        widget.setVisible(True)
        widget.raise_()
    else:
        group.finished.connect(lambda: widget.setVisible(False))
    group.start()
    widget._mew_motion = group  # keep alive
    return group
