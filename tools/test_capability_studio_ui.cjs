/* Local Playwright walkthrough for the isolated Odoo validation database. */
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const baseURL = process.env.ODOO_URL || "http://localhost:8070";
const database = process.env.ODOO_DATABASE || "inv00_capability_studio_validation";
const login = process.env.ODOO_LOGIN;
const password = process.env.ODOO_PASSWORD;
if (!login || !password) throw new Error("Set ODOO_LOGIN and ODOO_PASSWORD for the local test user.");

async function callModel(page, model, method, args = [], kwargs = {}) {
    const response = await page.evaluate(async ({ model, method, args, kwargs }) => {
        const result = await fetch(`/web/dataset/call_kw/${model}/${method}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ jsonrpc: "2.0", method: "call", params: { model, method, args, kwargs }, id: Date.now() }),
        });
        return result.json();
    }, { model, method, args, kwargs });
    if (response.error) throw new Error(response.error.data?.message || response.error.message || "Odoo RPC failed");
    return response.result;
}

(async () => {
    const browser = await chromium.launch({
        headless: true,
        executablePath: process.env.CHROME_EXECUTABLE || "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        args: ["--no-sandbox"],
    });
    const context = await browser.newContext({ serviceWorkers: "block" });
    // Odoo's local :8070 page is served by the regular worker; the evented
    // websocket port is separate. The Studio flow under test uses ordinary
    // authenticated RPC, so stub only the optional bus worker in this run.
    await context.route("**/bus/websocket_worker_bundle*", (route) => route.fulfill({
        status: 200,
        contentType: "application/javascript",
        body: "/* websocket bus omitted from isolated Studio walkthrough */",
    }));
    const page = await context.newPage();
    const pageErrors = [];
    let websocketAttempts = 0;
    if (context.routeWebSocket) {
        await context.routeWebSocket(/.*/, async (socket) => {
            websocketAttempts += 1;
            await socket.close({ code: 1000, reason: "Local test uses standard Odoo RPC" });
        });
    }
    page.on("pageerror", (error) => pageErrors.push(error.message));
    try {
        await page.goto(`${baseURL}/web/login?db=${encodeURIComponent(database)}`, { waitUntil: "domcontentloaded" });
        await page.locator('input[name="login"]').fill(login);
        await page.locator('input[name="password"]').fill(password);
        await page.locator('button[type="submit"]').click();
        await page.waitForURL(/\/(?:web|odoo)(?:[?#]|$)/, { timeout: 30000 });

        const actions = await callModel(page, "ir.actions.client", "search_read",
            [[['tag', '=', 'odoograph_capability_studio.main']]], { fields: ["id"], limit: 1 });
        assert.equal(actions.length, 1, "Capability Studio client action must be installed");

        // Provision a disposable authorized test identity as the local admin,
        // then perform the actual walkthrough under that user's ACLs.
        const groupRows = await callModel(page, "ir.model.data", "search_read", [[
            ["module", "=", "odoograph_capability_studio"], ["name", "=", "group_capability_manager"],
        ]], { fields: ["res_id"], limit: 1 });
        const users = await callModel(page, "res.users", "search_read", [[
            ["id", "=", 2],
        ]], { fields: ["company_id"], limit: 1 });
        assert.equal(groupRows.length, 1, "Capability Studio manager group must be installed");
        assert.equal(users.length, 1, "The local administrator must be authenticated");
        const companyId = users[0].company_id[0];
        const receivableAccounts = await callModel(page, "account.account", "search_read", [[
            ["account_type", "=", "asset_receivable"], ["reconcile", "=", true],
        ]], { fields: ["id"], limit: 1, context: { allowed_company_ids: [companyId] } });
        const incomeAccounts = await callModel(page, "account.account", "search_read", [[
            ["account_type", "=", "income"],
        ]], { fields: ["id"], limit: 1, context: { allowed_company_ids: [companyId] } });
        const journals = await callModel(page, "account.journal", "search_read", [[
            ["company_id", "=", companyId], ["type", "=", "sale"],
        ]], { fields: ["id"], limit: 1, context: { allowed_company_ids: [companyId] } });
        assert.ok(receivableAccounts.length && incomeAccounts.length && journals.length,
            "The isolated company needs receivable/income accounts and a sales journal");
        const suffix = Date.now().toString();
        const partnerName = `Synthetic Playwright Customer ${suffix}`;
        const partnerId = await callModel(page, "res.partner", "create", [{
            name: partnerName,
            company_id: companyId,
            property_account_receivable_id: receivableAccounts[0].id,
        }], { context: { allowed_company_ids: [companyId] } });
        const dueDate = new Date(Date.now() - 10 * 86400000).toISOString().slice(0, 10);
        const invoiceDate = new Date(Date.now() - 40 * 86400000).toISOString().slice(0, 10);
        const invoiceId = await callModel(page, "account.move", "create", [{
            move_type: "out_invoice", company_id: companyId, journal_id: journals[0].id,
            partner_id: partnerId, invoice_date: invoiceDate, invoice_date_due: dueDate,
            invoice_line_ids: [[0, 0, { name: "Synthetic Playwright line", quantity: 1,
                price_unit: 29.5, account_id: incomeAccounts[0].id }]],
        }], { context: { allowed_company_ids: [companyId] } });
        await callModel(page, "account.move", "action_post", [[invoiceId]],
            { context: { allowed_company_ids: [companyId] } });
        const testLogin = `capability-ui-${Date.now()}`;
        const testPassword = crypto.randomBytes(24).toString("base64url");
        const testUserId = await callModel(page, "res.users", "create", [{
            name: "Synthetic Capability Studio Playwright",
            login: testLogin,
            password: testPassword,
            company_id: companyId,
            company_ids: [[6, 0, [companyId]]],
            group_ids: [[6, 0, [groupRows[0].res_id]]],
        }]);
        assert.ok(testUserId, "The isolated UI test identity must be created");
        await page.context().clearCookies();
        await page.goto(`${baseURL}/web/login?db=${encodeURIComponent(database)}`, { waitUntil: "domcontentloaded" });
        await page.locator('input[name="login"]').fill(testLogin);
        await page.locator('input[name="password"]').fill(testPassword);
        await page.locator('button[type="submit"]').click();
        await page.waitForURL(/\/(?:web|odoo)(?:[?#]|$)/, { timeout: 30000 });
        await page.goto(`${baseURL}/web#action=${actions[0].id}`, { waitUntil: "domcontentloaded" });
        await page.getByRole("heading", { name: "Capability Studio" }).waitFor({ timeout: 30000 });

        const startedAt = new Date().toISOString().slice(0, 19).replace("T", " ");
        await page.getByRole("button", { name: "Proponer capacidad" }).click();
        await page.getByRole("status").filter({ hasText: "Se creó un borrador" }).waitFor();
        await page.getByRole("button", { name: "Validar contrato" }).click();
        await page.getByRole("status").filter({ hasText: "Contrato validado" }).waitFor();
        await page.getByRole("button", { name: "Aprobar esta versión" }).click();
        await page.getByRole("button", { name: "Publicar capacidad" }).waitFor();
        await page.getByRole("button", { name: "Publicar capacidad" }).click();
        await page.getByRole("button", { name: "Preparar ejecución" }).waitFor();
        await page.getByRole("button", { name: "Preparar ejecución" }).click();
        const syntheticRow = page.locator(".o_capability_invoice").filter({ hasText: partnerName });
        await syntheticRow.locator('input[type="checkbox"]').waitFor({ timeout: 30000 });
        await syntheticRow.locator('input[type="checkbox"]').check();
        await page.getByRole("button", { name: /Aprobar y crear las actividades seleccionadas \(1\)/ }).click();
        await page.locator(".o_capability_result").filter({ hasText: "completed" }).waitFor({ timeout: 30000 });
        await page.locator(".o_capability_result").filter({ hasText: "confirmed" }).waitFor();

        // This is a new authenticated HTTP request after the confirmation RPC
        // returned, so it observes the activity after the writer transaction commits.
        const activities = await callModel(page, "mail.activity", "search_read", [[
            ["summary", "=", "Seguimiento de cobro pendiente"],
            ["create_date", ">=", startedAt],
            ["user_id", "=", testUserId],
            ["res_id", "=", invoiceId],
        ]], { fields: ["id", "res_model", "res_id", "user_id", "summary"], limit: 20 });
        assert.equal(activities.length, 1, "Expected one activity visible after the write RPC committed");
        assert.equal(activities[0].res_model, "account.move");
        assert.equal(activities[0].res_id, invoiceId);
        assert.equal(activities[0].user_id[0], testUserId);
        assert.equal(activities[0].summary, "Seguimiento de cobro pendiente");
        assert.deepEqual(pageErrors, [], `Browser runtime errors: ${pageErrors.join("; ")}`);
        console.log(JSON.stringify({ result: "passed", runState: "completed", verification: "confirmed",
            independentlyObservedActivity: activities[0].id, browserErrors: pageErrors.length, websocketAttempts }));
    } finally {
        await browser.close();
    }
})().catch((error) => {
    console.error(error.stack || error.message);
    process.exitCode = 1;
});
