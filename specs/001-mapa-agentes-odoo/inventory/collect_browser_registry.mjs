import { spawn, execFileSync } from "node:child_process";
import { mkdtemp, readFile, realpath, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { basename, dirname, join, relative } from "node:path";
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import { setTimeout as delay } from "node:timers/promises";

const origin = "http://localhost:8070";
const database = "inv00_lab";
const chrome = process.argv[2] ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
const output = process.argv[3] ?? "specs/001-mapa-agentes-odoo/inventory/browser-registry.json";
const login = "inv00_browser_probe_" + randomBytes(8).toString("hex");
const password = randomBytes(24).toString("base64url");
const temp = await realpath(tmpdir());
const profile = await mkdtemp(join(temp, "inv00-browser-"));
let processHandle, cdp;

function odooShell(code, marker) {
    const result = execFileSync("docker", [
        "exec", "-i", "odoo20_app", "python3", "/opt/odoo/setup/odoo", "shell",
        "-c", "/etc/odoo/odoo.conf", "-d", database, "--no-http", "--log-level=error",
    ], { input: code, encoding: "utf8", timeout: 50000, stdio: ["pipe", "pipe", "pipe"] });
    const line = result.split(/\r?\n/).find((value) => value.startsWith(marker));
    if (!line) throw new Error("Missing expected Odoo Shell result");
    return JSON.parse(line.slice(marker.length));
}

async function until(check, label) {
    const ends = Date.now() + 45000;
    while (Date.now() < ends) {
        try {
            const value = await check();
            if (value) return value;
        } catch {
            // Chrome and the Odoo web client initialize asynchronously.
        }
        await delay(350);
    }
    throw new Error("Timed out: " + label);
}

async function connect(url) {
    const connection = new WebSocket(url);
    await once(connection, "open");
    let id = 0;
    const pending = new Map();
    connection.addEventListener("message", function ({ data }) {
        const reply = JSON.parse(data);
        const complete = pending.get(reply.id);
        if (complete) {
            pending.delete(reply.id);
            complete.resolve(reply);
        }
    });
    return {
        async call(method, params = {}) {
            const request = ++id;
            const response = new Promise((resolve) => pending.set(request, { resolve }));
            connection.send(JSON.stringify({ id: request, method, params }));
            const timer = AbortSignal.timeout(10000);
            const reply = await Promise.race([
                response, once(timer, "abort").then(() => { throw new Error("CDP timed out: " + method); }),
            ]);
            if (reply.error) throw new Error("CDP rejected " + method);
            return reply.result;
        },
        close() { connection.close(); },
    };
}

async function evaluate(expression) {
    const result = await cdp.call("Runtime.evaluate", { expression, returnByValue: true });
    if (result.exceptionDetails) throw new Error("Registry inspection failed");
    return result.result.value;
}

async function capture(url, expectedBackend) {
    await cdp.call("Page.navigate", { url });
    await until(async () => evaluate(
        "Boolean(window.odoo?.loader?.modules.get('@web/core/registry')?.registry) && " +
        "Boolean(document.querySelector('.o_web_client')) === " + expectedBackend +
        " && document.readyState === 'complete'"
    ), expectedBackend ? "authenticated web client" : "public login client");
    const collect = function () {
        const modules = window.odoo.loader.modules;
        const root = modules.get("@web/core/registry").registry;
        const result = {};
        const visit = function (registry, path) {
            const entries = registry.getEntries().map(([key, value]) => {
                if (path === "services") {
                    return { key, dependencies: Array.isArray(value.dependencies) ? value.dependencies : [],
                        async: Array.isArray(value.async) ? value.async : Boolean(value.async) };
                }
                return { key };
            });
            if (entries.length) result[path] = entries.sort((a, b) => a.key.localeCompare(b.key));
            for (const [name, child] of Object.entries(registry.subRegistries)) {
                visit(child, path === "root" ? name : path + "/" + name);
            }
        };
        visit(root, "root");
        return { categories: result, loaded_modules: modules.size };
    };
    return evaluate("(" + collect.toString() + ")()");
}

try {
    odooShell([
        "import json",
        "from odoo import Command",
        "assert env.cr.dbname == " + JSON.stringify(database),
        "group = env.ref('base.group_user')",
        "user = env['res.users'].with_context(no_reset_password=True, tracking_disable=True).create({",
        "'name': " + JSON.stringify(login) + ", 'login': " + JSON.stringify(login) + ",",
        "'password': " + JSON.stringify(password) + ", 'group_ids': [Command.set(group.ids)]})",
        "assert user._is_internal() and not user._is_admin()",
        "env.cr.commit()",
        "print('INV00_BROWSER_USER=' + json.dumps(True))",
    ].join("\n"), "INV00_BROWSER_USER=");

    processHandle = spawn(chrome, [
        "--headless=new", "--remote-debugging-port=0", "--remote-debugging-address=127.0.0.1",
        "--no-first-run", "--disable-background-networking", "--user-data-dir=" + profile, "about:blank",
    ], { windowsHide: true, stdio: "ignore" });
    const port = await until(async () => (await readFile(join(profile, "DevToolsActivePort"), "utf8")).split("\n")[0], "isolated Chrome");
    const tab = await until(async () => (await (await fetch("http://127.0.0.1:" + port + "/json/list")).json())
        .find((target) => target.type === "page"), "browser tab");
    cdp = await connect(tab.webSocketDebuggerUrl);
    await cdp.call("Page.enable");
    await cdp.call("Network.enable");
    const publicPage = await capture(origin + "/web/login?db=" + database, false);
    const response = await fetch(origin + "/web/session/authenticate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ jsonrpc: "2.0", method: "call", id: 1, params: { db: database, login, password } }),
    });
    const session = await response.json();
    const cookie = (response.headers.get("set-cookie") ?? "").match(/(?:^|,\s*)session_id=([^;]+)/);
    if (!session.result?.uid || !cookie) throw new Error("Authentication failed");
    await cdp.call("Network.setCookie", { name: "session_id", value: cookie[1], url: origin, httpOnly: true });
    const backend = await capture(origin + "/odoo", true);
    if (!backend.categories.services?.length) throw new Error("Missing backend service registry");
    const evidence = { database, contexts: { public_login: publicPage, internal_webclient: backend } };
    await writeFile(output, JSON.stringify(evidence) + "\n", "utf8");
    for (const [name, page] of Object.entries(evidence.contexts)) {
        const entries = Object.values(page.categories).reduce((sum, items) => sum + items.length, 0);
        console.log(name, "categories", Object.keys(page.categories).length, "entries", entries,
            "services", page.categories.services?.length ?? 0, "modules", page.loaded_modules);
    }
} finally {
    try {
        if (cdp) {
            await cdp.call("Browser.close").catch(() => {});
            cdp.close();
        }
        if (processHandle && processHandle.exitCode === null) {
            processHandle.kill();
            await Promise.race([once(processHandle, "exit"), delay(4000)]);
        }
        const resolved = await realpath(profile);
        if (dirname(resolved) !== temp || !basename(resolved).startsWith("inv00-browser-") ||
            relative(temp, resolved).startsWith("..")) throw new Error("Unexpected temporary profile path");
        await rm(resolved, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 });
    } finally {
        const cleaned = odooShell([
            "import json",
            "assert env.cr.dbname == " + JSON.stringify(database),
            "user = env['res.users'].with_context(active_test=False).search([('login', '=', " + JSON.stringify(login) + ")])",
            "partner = user.partner_id",
            "user.with_context(tracking_disable=True).unlink()",
            "partner.exists().filtered(lambda p: p.name == " + JSON.stringify(login) + ").unlink()",
            "env.cr.commit()",
            "print('INV00_BROWSER_CLEAN=' + json.dumps(not user.exists() and not partner.exists()))",
        ].join("\n"), "INV00_BROWSER_CLEAN=");
        if (!cleaned) throw new Error("Temporary records remain");
        console.log("temporary_records_remaining", 0);
    }
}
