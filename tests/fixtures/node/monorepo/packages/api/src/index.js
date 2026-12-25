import express from "express";

const app = express();
app.post("/orders", (req, res) => res.sendStatus(201));
