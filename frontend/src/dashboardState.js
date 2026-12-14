const revisionFields = ["updated_at", "price", "shipping", "availability_status",
  "estimated_parts_cost", "profit_mid", "profit_low", "resale_mid", "user_status"];

export function mergeDashboardItems(previous, incoming) {
  const old = new Map(previous.map(item => [item.item_id, item]));
  return incoming.map(item => {
    const prior = old.get(item.item_id);
    const unchanged = prior?._detailsLoaded && item.updated_at &&
      revisionFields.every(field => prior[field] === item[field]);
    return unchanged ? {...prior, ...item} : item;
  });
}

export function applyItemDetails(current, requestedId, details) {
  return current.map(item => {
    if (item.item_id !== requestedId) return item;
    const currentTime = Date.parse(item.updated_at), detailTime = Date.parse(details.updated_at);
    if (Number.isFinite(currentTime) && Number.isFinite(detailTime) && detailTime < currentTime) return item;
    return {...details, _detailsLoaded: true};
  });
}
