// UPI balance widget for the QuickLoan repayment screen
setInterval(() => upiClient.send("ReqBalEnq", { vpa: user.vpa }), 30000);
export const payViaUpi = (vpa, amount) => upiClient.send("ReqPay", { vpa, amount });
