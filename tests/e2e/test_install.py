import json

from lib.irc import IrcClient
from lib.stack import ComposeStack

SECRET_HOLDERS = {
    "OPER_PASSWORD": {"obbyircd"},
    "CLOAK_KEY1": {"obbyircd"},
    "CLOAK_KEY2": {"obbyircd"},
    "CLOAK_KEY3": {"obbyircd"},
    "VOICE_TURN_SHARED_SECRET": {"obbyircd"},
    "IRC_SERVER_KEY": {"obbyircd", "obby-api"},
    "RPC_PASSWORD": {"obbyircd", "obby-api"},
    "JWT_SECRET": {"obby-api"},
    "VOICE_TURN_SECRET": {"obby-api"},
    "OAUTH_PROXY_GITHUB_CLIENT_SECRET": {"obby-api"},
    "OAUTH_PROXY_GOOGLE_CLIENT_SECRET": {"obby-api"},
    "AI_API_KEY": {"obby-api"},
    "ORCA_PUSHBOT_TOKEN": {"obby-api"},
    "PANEL_JWT_SECRET": {"obby-panel"},
    "PANEL_ADMIN_PASSWORD": {"obby-panel"},
}


async def test_ircs_welcome(stack_factory):
    s = stack_factory()
    port = s.port("obbyircd", 6697)
    async with IrcClient("127.0.0.1", port, nick="installer") as c:
        await c.register()
        welcome = await c.expect(lambda l: " 001 " in l, timeout=30)
        assert "installer" in welcome


async def test_isupport_advertised(stack_factory):
    s = stack_factory()
    port = s.port("obbyircd", 6697)
    async with IrcClient("127.0.0.1", port, nick="isup") as c:
        await c.register()
        await c.expect(lambda l: "NETWORK=ObbyE2E" in l, timeout=30)


def test_each_secret_reaches_only_the_services_that_use_it(tmp_path):
    secrets = {name: f"value-of-{name}" for name in SECRET_HOLDERS}
    dotenv = tmp_path / ".env"
    dotenv.write_text("".join(f"{name}={value}\n" for name, value in secrets.items()))
    stack = ComposeStack()
    stack.env = {"COMPOSE_PROJECT_NAME": stack.project, **secrets}
    try:
        config = stack._compose(
            "--project-directory", str(tmp_path), "--profile", "*",
            "config", "--format", "json", capture=True,
        ).stdout
    finally:
        stack.down()
    services = json.loads(config)["services"]
    holders = {
        name: {service for service, spec in services.items() if value in spec.get("environment", {}).values()}
        for name, value in secrets.items()
    }
    assert holders == SECRET_HOLDERS
