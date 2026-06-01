# Example MCP prompts

Once the BizDataDoctor MCP server is connected to your AI client, try:

- "Scan my `orders.csv` file and tell me if it is safe for revenue reporting."
- "Compare Shopify orders and Stripe payments using `order_id` and show me mismatches."
- "Generate a data contract for this CRM leads export."
- "Find data quality issues that would break customer segmentation."
- "Is this customer file safe to import into my CRM?"
- "Explain the biggest business risks in this invoice dataset."

The assistant will call tools like `scan_dataset`, `compare_datasets`, and `infer_rules`, then
summarize the health score, critical issues, business impact, and recommended fixes.
