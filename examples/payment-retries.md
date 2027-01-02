Goal: recover checkout orders when the payment gateway times out.
Deploy the change to 5% of checkout traffic on Monday.
If a charge times out, retry it twice with a new request ID each time.
Mark the order paid when any request succeeds.
Verify that checkout completion improves after one hour.
Roll back if the checkout error rate increases.
