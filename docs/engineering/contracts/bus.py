"""D-Bus serialization test in memory. No system connection or privileged effect."""
import json
from pathlib import Path
import sys
import time

from gi.repository import Gio, GLib

request = json.load(sys.stdin)
xml = Path(__file__).with_name("Package1.xml").read_text()
interface = Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]
name = {"apt.install": "Install", "apt.upgrade": "Upgrade", "apt.reinstall": "Reinstall"}[request["operation"]]
method = interface.lookup_method(name)
fields = [arg.name for arg in method.in_args]
assert fields == list(request)
assert [a.name for a in method.out_args] == [
    "receipt_attempt", "receipt_digest", "result", "timestamp"
]
flags = Gio.DBusCapabilityFlags.NONE


def transport(message):
    return Gio.DBusMessage.new_from_blob(message.to_blob(flags), flags)


def signature(args):
    return "(" + "".join(arg.signature for arg in args) + ")"


path = "/org/aidevstation/Package1"
call = Gio.DBusMessage.new_method_call(None, path, interface.name, method.name)
call.set_serial(1)
call.set_body(GLib.Variant(signature(method.in_args), tuple(request[k] for k in fields)))
received = transport(call)
assert received.get_interface() == "org.aidevstation.Package1"
assert received.get_member() == name
assert received.get_signature() == "sssssss"
incoming = dict(zip(fields, received.get_body().unpack()))
assert incoming == request
assert incoming["operation"] == "apt." + name.lower()

reply = received.new_method_reply()
reply.set_serial(2)
reply.set_body(GLib.Variant(signature(method.out_args), (
    incoming["attempt"], incoming["digest"], "denied", int(time.time())
)))
response = transport(reply)
assert response.get_reply_serial() == call.get_serial()
assert response.get_signature() == "ssst"
print(json.dumps(dict(zip(
    ("attempt", "digest", "result", "timestamp"), response.get_body().unpack()
))))
