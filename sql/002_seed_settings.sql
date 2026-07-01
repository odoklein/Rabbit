INSERT INTO settings (key, value) VALUES
    ('max_results_default', '100'),
    ('concurrency', '4'),
    ('proxy_rotation', 'true'),
    ('download_delay', '2.0'),
    ('radius_default', '5000')
ON CONFLICT (key) DO NOTHING;
