"""Config flow for the Sunlight Sync integration.

The initial setup creates one template and one group. Everything else -
more templates, more groups, renaming, the sync interval - is managed
afterwards from the integration's Configure (options) menu.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    CONF_DAY_KELVIN,
    CONF_EVENING_KELVIN,
    CONF_GROUP_LIGHTS,
    CONF_GROUP_NAME,
    CONF_GROUP_TEMPLATE,
    CONF_GROUPS,
    CONF_INTERVAL_MINUTES,
    CONF_NIGHT_KELVIN,
    CONF_NIGHT_START,
    CONF_TEMPLATE_NAME,
    CONF_TEMPLATES,
    DEFAULT_DAY_KELVIN,
    DEFAULT_EVENING_KELVIN,
    DEFAULT_GROUP_NAME,
    DEFAULT_INTERVAL_MINUTES,
    DEFAULT_NIGHT_KELVIN,
    DEFAULT_NIGHT_START,
    DEFAULT_TEMPLATE_NAME,
    DOMAIN,
)


def _kelvin_selector() -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=1000, max=20000, step=50, mode=selector.NumberSelectorMode.BOX
        )
    )


def _template_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_TEMPLATE_NAME,
                default=defaults.get(CONF_TEMPLATE_NAME, DEFAULT_TEMPLATE_NAME),
            ): selector.TextSelector(selector.TextSelectorConfig()),
            vol.Required(
                CONF_DAY_KELVIN,
                default=defaults.get(CONF_DAY_KELVIN, DEFAULT_DAY_KELVIN),
            ): _kelvin_selector(),
            vol.Required(
                CONF_EVENING_KELVIN,
                default=defaults.get(CONF_EVENING_KELVIN, DEFAULT_EVENING_KELVIN),
            ): _kelvin_selector(),
            vol.Required(
                CONF_NIGHT_KELVIN,
                default=defaults.get(CONF_NIGHT_KELVIN, DEFAULT_NIGHT_KELVIN),
            ): _kelvin_selector(),
            vol.Required(
                CONF_NIGHT_START,
                default=defaults.get(CONF_NIGHT_START, DEFAULT_NIGHT_START),
            ): selector.TimeSelector(selector.TimeSelectorConfig()),
        }
    )


def _group_schema(
    defaults: dict[str, Any], template_names: list[str]
) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_GROUP_NAME,
                default=defaults.get(CONF_GROUP_NAME, DEFAULT_GROUP_NAME),
            ): selector.TextSelector(selector.TextSelectorConfig()),
            vol.Required(
                CONF_GROUP_LIGHTS, default=defaults.get(CONF_GROUP_LIGHTS, [])
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="light", multiple=True)
            ),
            vol.Required(
                CONF_GROUP_TEMPLATE,
                default=defaults.get(
                    CONF_GROUP_TEMPLATE,
                    template_names[0] if template_names else "",
                ),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=template_names,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
        }
    )


def _normalize_template(user_input: dict[str, Any]) -> dict[str, Any]:
    data = dict(user_input)
    data[CONF_TEMPLATE_NAME] = str(data[CONF_TEMPLATE_NAME]).strip()
    for key in (CONF_DAY_KELVIN, CONF_EVENING_KELVIN, CONF_NIGHT_KELVIN):
        data[key] = int(data[key])
    night_start = data[CONF_NIGHT_START]
    # The time selector returns a datetime.time; store its ISO string.
    data[CONF_NIGHT_START] = (
        night_start.isoformat()
        if hasattr(night_start, "isoformat")
        else str(night_start)
    )
    return data


def _normalize_group(user_input: dict[str, Any]) -> dict[str, Any]:
    data = dict(user_input)
    data[CONF_GROUP_NAME] = str(data[CONF_GROUP_NAME]).strip()
    data[CONF_GROUP_LIGHTS] = list(data.get(CONF_GROUP_LIGHTS) or [])
    data[CONF_GROUP_TEMPLATE] = str(data[CONF_GROUP_TEMPLATE])
    return data


class SunlightSyncConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Sunlight Sync."""

    VERSION = 2

    def __init__(self) -> None:
        self._template: dict[str, Any] | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """First step: create the first template."""
        errors: dict[str, str] = {}
        if user_input is not None:
            template = _normalize_template(user_input)
            if not template[CONF_TEMPLATE_NAME]:
                errors[CONF_TEMPLATE_NAME] = "empty_name"
            else:
                self._template = template
                return await self.async_step_group()
        return self.async_show_form(
            step_id="user",
            data_schema=_template_schema({}),
            errors=errors,
        )

    async def async_step_group(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Second step: create the first group using that template."""
        assert self._template is not None
        errors: dict[str, str] = {}
        if user_input is not None:
            group = _normalize_group(user_input)
            if not group[CONF_GROUP_NAME]:
                errors[CONF_GROUP_NAME] = "empty_name"
            elif not group[CONF_GROUP_LIGHTS]:
                errors[CONF_GROUP_LIGHTS] = "no_lights"
            else:
                data = {
                    CONF_TEMPLATES: [self._template],
                    CONF_GROUPS: [group],
                    CONF_INTERVAL_MINUTES: DEFAULT_INTERVAL_MINUTES,
                }
                return self.async_create_entry(title="Sunlight Sync", data=data)
        template_name = self._template[CONF_TEMPLATE_NAME]
        return self.async_show_form(
            step_id="group",
            data_schema=_group_schema({}, [template_name]),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return SunlightSyncOptionsFlow()


class SunlightSyncOptionsFlow(OptionsFlow):
    """Manage templates, groups and the sync interval."""

    def __init__(self) -> None:
        self._templates: list[dict[str, Any]] = []
        self._groups: list[dict[str, Any]] = []
        self._interval: int = DEFAULT_INTERVAL_MINUTES
        self._preserved: dict[str, Any] = {}
        self._editing_template: str | None = None
        self._editing_group: str | None = None

    def _load_current(self) -> None:
        # Local import to avoid a circular import at module load time.
        from . import migrate_flat_config

        config = migrate_flat_config(
            {**self.config_entry.data, **self.config_entry.options}
        )
        self._templates = [dict(t) for t in config.get(CONF_TEMPLATES, [])]
        self._groups = [dict(g) for g in config.get(CONF_GROUPS, [])]
        self._interval = int(
            config.get(CONF_INTERVAL_MINUTES, DEFAULT_INTERVAL_MINUTES)
        )
        # Keep any other settings (for example the device page's master
        # switch state) so saving here does not drop them.
        managed = {CONF_TEMPLATES, CONF_GROUPS, CONF_INTERVAL_MINUTES}
        self._preserved = {
            key: value for key, value in config.items() if key not in managed
        }

    def _template_names(self) -> list[str]:
        return [t[CONF_TEMPLATE_NAME] for t in self._templates]

    def _group_names(self) -> list[str]:
        return [g[CONF_GROUP_NAME] for g in self._groups]

    def _save(self) -> FlowResult:
        return self.async_create_entry(
            data={
                **self._preserved,
                CONF_TEMPLATES: self._templates,
                CONF_GROUPS: self._groups,
                CONF_INTERVAL_MINUTES: self._interval,
            }
        )

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if not self._templates and not self._groups:
            self._load_current()
        if user_input is not None:
            action = user_input["action"]
            if action == "save":
                if not self._templates or not self._groups:
                    return await self._show_menu(errors={"base": "need_setup"})
                return self._save()
            handler = {
                "add_template": self.async_step_add_template,
                "edit_template": self.async_step_pick_template,
                "remove_template": self.async_step_remove_template,
                "add_group": self.async_step_add_group,
                "edit_group": self.async_step_pick_group,
                "remove_group": self.async_step_remove_group,
                "interval": self.async_step_interval,
            }[action]
            return await handler()
        return await self._show_menu()

    async def _show_menu(self, errors: dict[str, str] | None = None) -> FlowResult:
        actions = ["add_template"]
        if self._templates:
            actions += ["edit_template", "remove_template", "add_group"]
        if self._groups:
            actions += ["edit_group", "remove_group"]
        actions += ["interval", "save"]
        schema = vol.Schema(
            {
                vol.Required("action"): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=actions,
                        mode=selector.SelectSelectorMode.LIST,
                        translation_key="options_action",
                    )
                )
            }
        )
        return self.async_show_form(
            step_id="init", data_schema=schema, errors=errors or {}
        )

    # -- templates ------------------------------------------------------

    async def async_step_add_template(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            template = _normalize_template(user_input)
            if not template[CONF_TEMPLATE_NAME]:
                errors[CONF_TEMPLATE_NAME] = "empty_name"
            elif template[CONF_TEMPLATE_NAME] in self._template_names():
                errors[CONF_TEMPLATE_NAME] = "duplicate_template"
            else:
                self._templates.append(template)
                return await self.async_step_init()
        return self.async_show_form(
            step_id="add_template",
            data_schema=_template_schema({}),
            errors=errors,
        )

    async def async_step_pick_template(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            self._editing_template = user_input[CONF_TEMPLATE_NAME]
            return await self.async_step_edit_template()
        schema = vol.Schema(
            {
                vol.Required(CONF_TEMPLATE_NAME): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=self._template_names(),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(step_id="pick_template", data_schema=schema)

    async def async_step_edit_template(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        current = next(
            t
            for t in self._templates
            if t[CONF_TEMPLATE_NAME] == self._editing_template
        )
        errors: dict[str, str] = {}
        if user_input is not None:
            template = _normalize_template(user_input)
            new_name = template[CONF_TEMPLATE_NAME]
            if not new_name:
                errors[CONF_TEMPLATE_NAME] = "empty_name"
            elif (
                new_name != self._editing_template
                and new_name in self._template_names()
            ):
                errors[CONF_TEMPLATE_NAME] = "duplicate_template"
            else:
                index = self._templates.index(current)
                self._templates[index] = template
                if new_name != self._editing_template:
                    # Keep groups pointing at the renamed template.
                    for group in self._groups:
                        if group[CONF_GROUP_TEMPLATE] == self._editing_template:
                            group[CONF_GROUP_TEMPLATE] = new_name
                self._editing_template = None
                return await self.async_step_init()
        return self.async_show_form(
            step_id="edit_template",
            data_schema=_template_schema(current),
            errors=errors,
        )

    async def async_step_remove_template(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_TEMPLATE_NAME]
            if any(g[CONF_GROUP_TEMPLATE] == name for g in self._groups):
                errors[CONF_TEMPLATE_NAME] = "template_in_use"
            else:
                self._templates = [
                    t for t in self._templates if t[CONF_TEMPLATE_NAME] != name
                ]
                return await self.async_step_init()
        schema = vol.Schema(
            {
                vol.Required(CONF_TEMPLATE_NAME): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=self._template_names(),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(
            step_id="remove_template", data_schema=schema, errors=errors
        )

    # -- groups -----------------------------------------------------------

    async def async_step_add_group(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if not self._templates:
            return await self._show_menu(errors={"base": "need_template"})
        errors: dict[str, str] = {}
        if user_input is not None:
            group = _normalize_group(user_input)
            if not group[CONF_GROUP_NAME]:
                errors[CONF_GROUP_NAME] = "empty_name"
            elif group[CONF_GROUP_NAME] in self._group_names():
                errors[CONF_GROUP_NAME] = "duplicate_group"
            elif not group[CONF_GROUP_LIGHTS]:
                errors[CONF_GROUP_LIGHTS] = "no_lights"
            else:
                self._groups.append(group)
                return await self.async_step_init()
        return self.async_show_form(
            step_id="add_group",
            data_schema=_group_schema({}, self._template_names()),
            errors=errors,
        )

    async def async_step_pick_group(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            self._editing_group = user_input[CONF_GROUP_NAME]
            return await self.async_step_edit_group()
        schema = vol.Schema(
            {
                vol.Required(CONF_GROUP_NAME): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=self._group_names(),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(step_id="pick_group", data_schema=schema)

    async def async_step_edit_group(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        current = next(
            g for g in self._groups if g[CONF_GROUP_NAME] == self._editing_group
        )
        errors: dict[str, str] = {}
        if user_input is not None:
            group = _normalize_group(user_input)
            new_name = group[CONF_GROUP_NAME]
            if not new_name:
                errors[CONF_GROUP_NAME] = "empty_name"
            elif new_name != self._editing_group and new_name in self._group_names():
                errors[CONF_GROUP_NAME] = "duplicate_group"
            elif not group[CONF_GROUP_LIGHTS]:
                errors[CONF_GROUP_LIGHTS] = "no_lights"
            else:
                index = self._groups.index(current)
                self._groups[index] = group
                self._editing_group = None
                return await self.async_step_init()
        return self.async_show_form(
            step_id="edit_group",
            data_schema=_group_schema(current, self._template_names()),
            errors=errors,
        )

    async def async_step_remove_group(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            name = user_input[CONF_GROUP_NAME]
            self._groups = [
                g for g in self._groups if g[CONF_GROUP_NAME] != name
            ]
            return await self.async_step_init()
        schema = vol.Schema(
            {
                vol.Required(CONF_GROUP_NAME): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=self._group_names(),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(step_id="remove_group", data_schema=schema)

    # -- interval ---------------------------------------------------------

    async def async_step_interval(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        if user_input is not None:
            self._interval = int(user_input[CONF_INTERVAL_MINUTES])
            return await self.async_step_init()
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_INTERVAL_MINUTES, default=self._interval
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1,
                        max=240,
                        step=1,
                        mode=selector.NumberSelectorMode.BOX,
                    )
                )
            }
        )
        return self.async_show_form(step_id="interval", data_schema=schema)
