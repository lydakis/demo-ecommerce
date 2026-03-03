const express = require('express');
const winston = require('winston');
const { Pool } = require('pg');
const multer = require('multer');
const path = require('path');
const fs = require('fs');

const app = express();
app.use(express.json());

// --- Environment-based configuration ---
const DB_HOST = process.env.DB_HOST || 'localhost';
const DB_PASSWORD = process.env.DB_PASSWORD;
const DB_NAME = process.env.DB_NAME || 'ecommerce';
const DB_USER = process.env.DB_USER || 'webstore';
const DB_PORT = parseInt(process.env.DB_PORT) || 5432;
const STRIPE_API_KEY = process.env.STRIPE_API_KEY;
const SESSION_SECRET = process.env.SESSION_SECRET;
const REDIS_URL = process.env.REDIS_URL;
const WORKER_QUEUE_URL = process.env.WORKER_QUEUE_URL;

// --- Database connection ---
const pool = new Pool({
  host: DB_HOST,
  port: DB_PORT,
  database: DB_NAME,
  user: DB_USER,
  password: DB_PASSWORD,
});

// --- Winston logger configured for container (stdout) ---
const logger = winston.createLogger({
  level: 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.json()
  ),
  transports: [
    new winston.transports.Console()
  ],
});

// --- Container-friendly storage paths ---
const SHARED_UPLOADS_DIR = process.env.UPLOADS_DIR || '/app/uploads';
const CACHE_DIR = process.env.CACHE_DIR || '/app/cache';

// Create directories if they don't exist
fs.mkdirSync(SHARED_UPLOADS_DIR, { recursive: true });
fs.mkdirSync(CACHE_DIR, { recursive: true });

const upload = multer({
  dest: SHARED_UPLOADS_DIR,
  limits: { fileSize: 50 * 1024 * 1024 },
});

// --- Routes ---
app.get('/health', (req, res) => {
  res.status(200).json({ status: 'healthy', service: 'web-store' });
});

app.get('/', (req, res) => {
  logger.info('Homepage visited');
  res.json({ message: 'Welcome to the Web Store' });
});

app.get('/products', async (req, res) => {
  try {
    const result = await pool.query('SELECT * FROM products LIMIT 50');
    res.json(result.rows);
  } catch (err) {
    logger.error('Failed to fetch products', { error: err.message });
    res.status(500).json({ error: 'Database error' });
  }
});

app.post('/upload', upload.single('file'), (req, res) => {
  logger.info('File uploaded', { filename: req.file.originalname });
  res.json({ path: req.file.path });
});

app.post('/orders', async (req, res) => {
  try {
    const { items, payment_token } = req.body;
    // Process payment via Stripe
    logger.info('Processing order', { items: items.length });
    // Enqueue for worker processing
    res.json({ status: 'order_queued' });
  } catch (err) {
    logger.error('Order failed', { error: err.message });
    res.status(500).json({ error: 'Order processing failed' });
  }
});

// --- Start server ---
const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  logger.info(`Web store listening on port ${PORT}`);
  console.log(`Server started on port ${PORT}`);
});