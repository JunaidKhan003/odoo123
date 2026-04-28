import { test, expect, describe } from "@odoo/hoot";
import { mountWithCleanup } from "@web/../tests/web_test_helpers";
import { setupPosEnv, makeOrder } from "@point_of_sale/../tests/unit/utils";
import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { definePosModels } from "@point_of_sale/../tests/unit/data/generate_model_definitions";
const { DateTime } = luxon;

definePosModels();

test("_onUpdateSelectedOrderline: refund moves to next", async () => {
    const store = await setupPosEnv();
    const order = store.addNewOrder();

    const comboLine = await store.addLineToCurrentOrder({
        product_tmpl_id: store.models["product.template"].get(7),
        payload: [
            [
                { combo_item_id: store.models["product.combo.item"].get(1), qty: 1 },
                { combo_item_id: store.models["product.combo.item"].get(3), qty: 1 },
            ],
            [],
        ],
        configure: false,
    });
    const line2Refund = await store.addLineToCurrentOrder({
        product_tmpl_id: store.models["product.template"].get(8),
        qty: 2,
    });

    const line1 = await store.addLineToCurrentOrder({
        product_tmpl_id: store.models["product.template"].get(5),
        qty: 3,
    });
    const line2 = await store.addLineToCurrentOrder({
        product_tmpl_id: store.models["product.template"].get(6),
    });
    order.state = "paid";

    // refund `line2Refund`
    const refundedOrder = store.createNewOrder();
    const refundingLine = await store.addLineToOrder(
        { product_tmpl_id: store.models["product.template"].get(8), qty: -2 },
        refundedOrder
    );
    line2Refund.refund_orderline_ids = [refundingLine.id];
    refundedOrder.state = "paid";

    const ticketScreen = await mountWithCleanup(TicketScreen);
    ticketScreen.onClickOrder(order);
    expect(ticketScreen.getSelectedOrderlineId()).toBe(comboLine.id);
    ticketScreen._onUpdateSelectedOrderline({ key: "Enter", buffer: "1" });
    expect(ticketScreen.getSelectedOrderlineId()).toBe(line1.id);
    ticketScreen._onUpdateSelectedOrderline({ key: "Enter", buffer: "2" });
    expect(ticketScreen.getSelectedOrderlineId()).toBe(line1.id);
    ticketScreen._onUpdateSelectedOrderline({ key: "Enter", buffer: "3" });
    expect(ticketScreen.getSelectedOrderlineId()).toBe(line2.id);
});

test("activeOrderFilter", async () => {
    const store = await setupPosEnv();
    const order = store.addNewOrder();
    const screen = await mountWithCleanup(TicketScreen);

    order.getScreenData = () => ({ name: "PaymentScreen" });
    order.state = "draft";
    expect(screen.activeOrderFilter(order)).toBe(true);
    order.state = "cancel";
    expect(screen.activeOrderFilter(order)).toBe(true);
    order.state = "paid";
    expect(screen.activeOrderFilter(order)).toBe(false);
    order.getScreenData = () => ({ name: "TipScreen" });
    expect(screen.activeOrderFilter(order)).toBe(true);
});

describe("getFilteredOrderList", () => {
    // --- Filter: SYNCED vs ACTIVE ---
    test("SYNCED returns only finalized orders", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        makeOrder(store, { state: "draft" });
        const actual = makeOrder(store, { state: "paid" });

        screen.state.filter = "SYNCED";
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(1);
        expect(result[0].uuid).toBe(actual.uuid);
    });

    test("ACTIVE_ORDERS uses activeOrderFilter", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        const actual = makeOrder(store, { state: "draft" });
        makeOrder(store, { state: "paid", getScreenData: () => ({ name: "PaymentScreen" }) });

        screen.state.filter = "ACTIVE_ORDERS";
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(1);
        expect(result[0].uuid).toBe(actual.uuid);
    });

    // --- Secondary filter: CANCELLED ---
    test("CANCELLED filters to cancel state only", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        makeOrder(store, { state: "draft" });
        const actual = makeOrder(store, { state: "cancel" });

        screen.state.filter = "CANCELLED";
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(1);
        expect(result[0].uuid).toBe(actual.uuid);
    });

    // --- Secondary filter: screen-based (e.g. PAYMENT) ---
    test("screen-based filter maps correctly", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        const actual = makeOrder(store, {
            state: "draft",
            getScreenData: () => ({ name: "PaymentScreen" }),
        });
        makeOrder(store, { state: "draft", getScreenData: () => ({ name: "ProductScreen" }) });

        screen.state.filter = "PAYMENT";
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(1);
        expect(result[0].uuid).toBe(actual.uuid);
    });

    // --- Search ---
    test("searchTerm applies fuzzyLookup", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        const actual = makeOrder(store, { pos_reference: "Order 00001" });
        makeOrder(store, { pos_reference: "Order 00002" });

        screen.state.filter = "ACTIVE_ORDERS";
        screen.state.search = { fieldName: "RECEIPT_NUMBER", searchTerm: "00001" };
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(1);
        expect(result[0].uuid).toBe(actual.uuid);
    });

    test("partnerId filters to that partner when fieldName is PARTNER", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        const actual = makeOrder(store, { partner_id: { id: 1 } });
        makeOrder(store, { partner_id: { id: 2 } });

        screen.state.filter = "ACTIVE_ORDERS";
        screen.state.search = { fieldName: "PARTNER", searchTerm: "", partnerId: 1 };
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(1);
        expect(result[0].uuid).toBe(actual.uuid);
    });

    // --- Preset ---
    test("selectedPreset filters by preset_id", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        const actual = makeOrder(store, { preset_id: { id: 10, use_timing: false } });
        makeOrder(store, { preset_id: { id: 20, use_timing: false } });

        screen.state.filter = "ACTIVE_ORDERS";
        screen.state.selectedPreset = { id: 10, use_timing: false };
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(1);
        expect(result[0].uuid).toBe(actual.uuid);
    });

    // --- Sorting ---
    test("ACTIVE sorts ascending by date", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        const older = makeOrder(store, { date_order: DateTime.now().minus({ hours: 1 }) });
        const newer = makeOrder(store, { date_order: DateTime.now() });

        screen.state.filter = "ACTIVE_ORDERS";
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(2);
        expect(result[0].uuid).toBe(older.uuid);
        expect(result[1].uuid).toBe(newer.uuid);
    });

    test("SYNCED sorts descending by date", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        const older = makeOrder(store, {
            state: "paid",
            date_order: DateTime.now().minus({ hours: 1 }),
        });
        const newer = makeOrder(store, { state: "paid", date_order: DateTime.now() });

        screen.state.filter = "SYNCED";
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(2);
        expect(result[0].uuid).toBe(newer.uuid);
        expect(result[1].uuid).toBe(older.uuid);
    });

    test("same date falls back to pos_reference number sort", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        const now = DateTime.now();
        const order2 = makeOrder(store, { date_order: now, pos_reference: "Order 00002" });
        const order1 = makeOrder(store, { date_order: now, pos_reference: "Order 00001" });

        screen.state.filter = "ACTIVE_ORDERS";
        const result = screen.getFilteredOrderList();

        expect(result.length).toBe(2);
        expect(result[0].uuid).toBe(order1.uuid);
        expect(result[1].uuid).toBe(order2.uuid);
    });

    // --- use_timing preset sort ---
    test("use_timing sorts unfinished timers first, ascending", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        const urgent = makeOrder(store, { preset_id: { id: 10, use_timing: true } });
        const done = makeOrder(store, { preset_id: { id: 10, use_timing: true } });

        screen.state.selectedPreset = { id: 10, use_timing: true };
        screen.state.filter = "ACTIVE_ORDERS";
        screen.orderTimers = {
            [urgent.uuid]: 30, // 30s left — not finished
            [done.uuid]: 0, // finished
        };

        const result = screen.getFilteredOrderList();
        expect(result.length).toBe(2);
        expect(result[0].uuid).toBe(urgent.uuid);
        expect(result[1].uuid).toBe(done.uuid);
    });

    // --- Pagination ---
    test("pagination slices correctly", async () => {
        const store = await setupPosEnv();
        const screen = await mountWithCleanup(TicketScreen);

        for (let i = 0; i < 5; i++) {
            makeOrder(store);
        }

        screen.state.filter = "ACTIVE_ORDERS";
        screen.state.nbrByPage = 2;
        screen.state.page = 2;

        const result = screen.getFilteredOrderList();
        expect(result.length).toBe(2);
    });
});

test("getStatus", async () => {
    const store = await setupPosEnv();
    const screen = await mountWithCleanup(TicketScreen);
    const order = makeOrder(store, { state: "cancel" });

    expect(screen.getStatus(order)).toBe("Cancelled");

    order.state = "paid";
    order.getScreenData = () => ({ name: "" });
    expect(screen.getStatus(order)).toBe("Paid");

    order.getScreenData = () => ({ name: "PaymentScreen" });
    screen.state.filter = "SYNCED";
    expect(screen.getStatus(order)).toBe("Paid");

    order.state = "draft";
    screen.state.filter = "ACTIVE_ORDERS";
    expect(screen.getStatus(order)).toBe("Payment");
});
