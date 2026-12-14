# -*- coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 Patanegra Soft <https://patanegra.com>
"""Reading a photo with the agent's vision providers. Public: capture kinds call it.

One photo, one completion. It does not enter the chat.
"""
import logging

from .secretary_identity import SECRETARY_AGENT_CODE, SECRETARY_DOOR

_logger = logging.getLogger(__name__)

_READ_IMAGE_TOKENS = 4096
_READ_IMAGE_RETRY = 8192


def read_image(env, message, images, remote_ip=None, unfinished=None):
    """``(content, error)`` for ``images`` read with ``message``.

    ``unfinished(content)`` says the answer was cut off; then it is asked
    once more with room for a longer answer.
    """
    from odoo.addons.pns_ai_mcp.utils.agent_engine import (
        llm_completion_for_agent,
    )
    from odoo.addons.pns_ai_mcp.utils.inference_audit import inference_audit

    if not (message or '').strip():
        return '', 'the reading context is not active'

    def _ask(max_tokens):
        return llm_completion_for_agent(
            env,
            'Follow the user message. Do not add a question or an offer.',
            message,
            consumer_key='secretary',
            agent_code=SECRETARY_AGENT_CODE,
            images=images,
            max_tokens=max_tokens,
            need='vision',
            disable_thinking=True,
        )

    try:
        with inference_audit(
            env,
            endpoint='read_image',
            source_channel=SECRETARY_DOOR,
            user_id=env.uid,
            agent_code=SECRETARY_AGENT_CODE,
            user_prompt=message,
            remote_ip=remote_ip or (env.context or {}).get('secretary_remote_ip'),
        ):
            result = _ask(_READ_IMAGE_TOKENS) or {}
            content = result.get('content') or ''
            err = (result.get('error') or '').strip()
            if err and not content:
                return '', err
            if unfinished is None or not unfinished(content):
                return content, err
            _logger.warning('Secretary: image JSON was cut off; asking again')
            again = _ask(_READ_IMAGE_RETRY) or {}
            more = again.get('content') or ''
            if more.strip():
                return more, (again.get('error') or '').strip()
            return content, err
    except Exception:
        _logger.exception('Secretary: image read failed')
        return '', 'image read failed'
