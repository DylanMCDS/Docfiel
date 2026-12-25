const express = require("express");
const users = require("./routes/users");

const app = express();
app.set("port", process.env.PORT);
app.get("port");
app.get("/health", (req, res) => res.send("ok"));
app.use("/api/users", express.json(), users);
app.listen(app.get("port"));
