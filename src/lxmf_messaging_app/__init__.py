import os

import arrow
import click
import LXMF
import questionary as qu
import RNS
from custom_shell import Shell

APP_NAME = "lma"
RNS_CFG_PATH = qu.path("RNS Config path", only_directories=True).unsafe_ask()
WHO = qu.text("name").unsafe_ask()

RNS.Reticulum(RNS_CFG_PATH)
router = LXMF.LXMRouter(
    storagepath=os.path.join(
        click.get_app_dir(APP_NAME),
        str(arrow.utcnow().microsecond % 1000)
    )
)

identity = RNS.Identity()
dest = router.register_delivery_identity(identity, display_name=WHO)


on_delivered = lambda m: print(f"Delivered \"{m.title_as_string()}\"")
on_failed = lambda m: print(f"Failed to deliver \"{m.title_as_string()}\"")

def get_name(h):
    app_data = RNS.Identity.recall_app_data(h)
    if app_data:
        return LXMF.display_name_from_app_data(app_data)

def on_lxmf_message(message: LXMF.LXMessage):
    verified = "" if message.signature_validated else "!"
    sender = get_name(message.source_hash)
    print(f"[{verified}] {sender}:\n{message.title_as_string()}\n\t{message.content_as_string()}", flush=True)

router.register_delivery_callback(on_lxmf_message)

@click.command()
def send_msg():
    """Sends a message"""
    title = qu.text("title").unsafe_ask()
    text = qu.text("message").unsafe_ask()
    to = qu.select(
        "to",
        [qu.Choice(value=idnt.hex(), title=get_name(idnt)) for idnt in RNS.Identity.known_destinations]
    ).unsafe_ask()

    dest_hash = bytes.fromhex(to)

    app_name, aspects = RNS.Destination.app_and_aspects_from_name(dest.name)  # pyright: ignore[reportOptionalMemberAccess]
    to_dest = RNS.Destination(
        RNS.Identity.recall(dest_hash),
        RNS.Destination.OUT,
        RNS.Destination.SINGLE,
        app_name, *aspects,
    )

    msg = LXMF.LXMessage(
        to_dest,
        dest,
        text,
        title=title,
        desired_method=LXMF.LXMessage.DIRECT,
    )
    msg.register_delivery_callback(on_delivered)
    msg.register_failed_callback(on_failed)
    router.handle_outbound(msg)

@click.command()
def list_ids():
    """Lists all announced identities and their usernames"""
    for user, data in RNS.Identity.known_destinations.items():
        name = LXMF.display_name_from_app_data(RNS.Identity.recall_app_data(user))
        print(
            f"{user.hex()}: {name} (last seen {arrow.get(data[0]).humanize()})"
        )

@click.command()
def announce():
    """Announces your identity"""
    dest.announce()  # pyright: ignore[reportOptionalMemberAccess]

shell = Shell(prompt=f"{APP_NAME}> ", intro=f"Welcome to {APP_NAME}")
shell["send"] = send_msg
shell["ann"] = announce
shell["list"] = list_ids

shell.run()
