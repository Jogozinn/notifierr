import assert from "node:assert/strict";
import { test } from "node:test";
import { mergeDashboardItems, applyItemDetails } from "../src/dashboardState.js";

test("unchanged background data preserves loaded evidence without retaining removed listings", () => {
  const previous=[{item_id:"a",updated_at:"2026-12-13T01:00:00Z",price:50,_detailsLoaded:true,raw_description:"evidence"}, {item_id:"removed"}];
  const merged=mergeDashboardItems(previous,[{item_id:"a",updated_at:"2026-12-13T01:00:00Z",price:50}]);
  assert.equal(merged.length,1);
  assert.equal(merged[0].raw_description,"evidence");
  assert.equal(merged[0]._detailsLoaded,true);
});

test("a changed valuation invalidates expanded evidence for lazy reload", () => {
  const prior={item_id:"a",updated_at:"same",profit_mid:10,_detailsLoaded:true,raw_description:"old"};
  const merged=mergeDashboardItems([prior],[{item_id:"a",updated_at:"same",profit_mid:20}]);
  assert.equal(merged[0].profit_mid,20);
  assert.equal(merged[0]._detailsLoaded,undefined);
});

test("a slow older detail response cannot overwrite a newer listing", () => {
  const current=[{item_id:"a",updated_at:"2026-12-13T02:00:00Z",price:100}];
  assert.deepEqual(applyItemDetails(current,"a",{item_id:"a",updated_at:"2026-12-13T01:00:00Z",price:50}),current);
  assert.equal(applyItemDetails(current,"a",{item_id:"a",updated_at:"2026-12-13T03:00:00Z",price:120})[0].price,120);
});
