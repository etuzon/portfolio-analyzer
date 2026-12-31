import Gio from "gi://Gio";
import GLib from "gi://GLib";

const watcher = "org.kde.StatusNotifierWatcher";
const itemPath = "/StatusNotifierItem";
const menuPath = "/MenuBar";
const iconDirectory = ARGV[0];
const iconPath = name => GLib.build_filenamev([iconDirectory, name + "@2x.png"]);
const loop = new GLib.MainLoop(null, false);

const item = {
  Category: "ApplicationStatus",
  Id: "accounts-manager-tray",
  Status: "Active",
  ItemIsMenu: false,
  Menu: menuPath,
  IconName: iconPath("portfolio"),
  Title: "Accounts Manager",
  get ToolTip() {
    return ["", [], this.Title, ""];
  },
  Activate() {
    print("activate");
  },
};

const exported = Gio.DBusExportedObject.wrapJSObject(`
<node>
  <interface name="org.kde.StatusNotifierItem">
    <method name="Activate">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <property name="Category" type="s" access="read"/>
    <property name="Id" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="ItemIsMenu" type="b" access="read"/>
    <property name="Menu" type="o" access="read"/>
    <property name="IconName" type="s" access="read"/>
    <property name="Title" type="s" access="read"/>
    <property name="ToolTip" type="(sa(iiay)ss)" access="read"/>
    <signal name="NewIcon"/>
    <signal name="NewToolTip"/>
  </interface>
</node>`, item);

// GNOME requires a menu path before it will display a StatusNotifierItem.
// Export an empty menu so activation stays on the icon.
const menu = Gio.DBusExportedObject.wrapJSObject(`
<node>
  <interface name="com.canonical.dbusmenu">
    <property name="Version" type="u" access="read"/>
    <method name="GetLayout">
      <arg type="i" direction="in"/>
      <arg type="i" direction="in"/>
      <arg type="as" direction="in"/>
      <arg type="u" direction="out"/>
      <arg type="(ia{sv}av)" direction="out"/>
    </method>
    <method name="GetGroupProperties">
      <arg type="ai" direction="in"/>
      <arg type="as" direction="in"/>
      <arg type="a(ia{sv})" direction="out"/>
    </method>
  </interface>
</node>`, {
  Version: 3,
  GetLayout() {
    return [1, [0, {}, []]];
  },
  GetGroupProperties() {
    return [[0, {}]];
  },
});

const bus = Gio.bus_get_sync(Gio.BusType.SESSION, null);
menu.export(bus, menuPath);
exported.export(bus, itemPath);
const watchId = Gio.bus_watch_name_on_connection(bus, watcher, Gio.BusNameWatcherFlags.NONE,
  (connection, _name, owner) => {
    connection.call(owner, "/StatusNotifierWatcher", watcher, "RegisterStatusNotifierItem",
      new GLib.Variant("(s)", [itemPath]), null, Gio.DBusCallFlags.NONE, 2000, null, (_connection, result) => {
        try {
          connection.call_finish(result);
          print("ready");
        } catch (error) {
          printerr(error.message);
          loop.quit();
        }
      });
  }, null);

const { InputStream } = await import("gi://GioUnix").then(module => module.default)
  .catch(() => ({ InputStream: Gio.UnixInputStream }));
const input = new Gio.DataInputStream({ base_stream: new InputStream({ fd: 0, close_fd: false }) });
function readUpdate() {
  input.read_line_async(GLib.PRIORITY_DEFAULT, null, (_input, result) => {
    const [line] = input.read_line_finish_utf8(result);
    if (line === null) {
      loop.quit();
      return;
    }
    const { badged, tooltip } = JSON.parse(line);
    const icon = iconPath(badged ? "alarm" : "portfolio");
    if (icon !== item.IconName) {
      item.IconName = icon;
      exported.emit_signal("NewIcon", null);
    }
    if (tooltip !== item.Title) {
      item.Title = tooltip;
      exported.emit_property_changed("Title", new GLib.Variant("s", item.Title));
      exported.emit_signal("NewToolTip", null);
    }
    readUpdate();
  });
}

readUpdate();
loop.run();
Gio.bus_unwatch_name(watchId);
exported.unexport();
menu.unexport();
