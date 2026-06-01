-- ─────────────────────────────────────────────────────────────
-- Synthetic Training & Demo Data
-- Demo patient: Lakshmi Devi  |  Phone: +91 7801081329
-- ─────────────────────────────────────────────────────────────

-- ── Phone numbers ─────────────────────────────────────────────
INSERT INTO phone_numbers (id, number, whatsapp_opt_in, opt_in_at) VALUES
  ('c1000000-0000-0000-0000-000000000001', '+917801081329', TRUE, NOW() - INTERVAL '60 days'),
  ('c1000000-0000-0000-0000-000000000002', '+919876543210', TRUE, NOW() - INTERVAL '55 days'),
  ('c1000000-0000-0000-0000-000000000003', '+919988776655', TRUE, NOW() - INTERVAL '50 days'),
  ('c1000000-0000-0000-0000-000000000004', '+918877665544', TRUE, NOW() - INTERVAL '45 days'),
  ('c1000000-0000-0000-0000-000000000005', '+917766554433', TRUE, NOW() - INTERVAL '40 days'),
  ('c1000000-0000-0000-0000-000000000006', '+916655443322', TRUE, NOW() - INTERVAL '35 days')
ON CONFLICT (number) DO NOTHING;

-- ── Family card (Lakshmi + Ravi share +91 7801081329) ─────────
INSERT INTO family_cards (id, card_number, primary_phone_id) VALUES
  ('d1000000-0000-0000-0000-000000000001', 'FC-DEMO-001',
   'c1000000-0000-0000-0000-000000000001')
ON CONFLICT (id) DO NOTHING;

-- ── Patients ──────────────────────────────────────────────────
INSERT INTO patients
  (id, registration_number, name, dob, age, gender, address,
   phone_id, family_card_id, language_preference) VALUES

  -- DEMO patient — +91 7801081329
  ('e1000000-0000-0000-0000-000000000001',
   'REG-DEMO-001', 'Lakshmi Devi',
   '1972-04-12', 52, 'Female',
   'Flat 4B, Srinivasa Nilayam, Ameerpet, Hyderabad',
   'c1000000-0000-0000-0000-000000000001',
   'd1000000-0000-0000-0000-000000000001', 'te'),

  -- Husband on same family card
  ('e1000000-0000-0000-0000-000000000002',
   'REG-DEMO-002', 'Ravi Kumar',
   '1969-08-20', 55, 'Male',
   'Flat 4B, Srinivasa Nilayam, Ameerpet, Hyderabad',
   'c1000000-0000-0000-0000-000000000001',
   'd1000000-0000-0000-0000-000000000001', 'hi'),

  ('e1000000-0000-0000-0000-000000000003',
   'REG-DEMO-003', 'Mohammed Irfan',
   '1985-11-03', 39, 'Male',
   '12-4-56, Mehdipatnam, Hyderabad',
   'c1000000-0000-0000-0000-000000000002', NULL, 'en'),

  ('e1000000-0000-0000-0000-000000000004',
   'REG-DEMO-004', 'Priya Sharma',
   '1990-06-15', 34, 'Female',
   '302, Green Valley Apartments, Jubilee Hills',
   'c1000000-0000-0000-0000-000000000003', NULL, 'hi'),

  ('e1000000-0000-0000-0000-000000000005',
   'REG-DEMO-005', 'Suresh Reddy',
   '1965-03-28', 59, 'Male',
   '8-2-293, Banjara Hills, Hyderabad',
   'c1000000-0000-0000-0000-000000000004', NULL, 'te'),

  ('e1000000-0000-0000-0000-000000000006',
   'REG-DEMO-006', 'Anitha Rao',
   '1978-09-07', 46, 'Female',
   '45, Street 3, Kondapur, Hyderabad',
   'c1000000-0000-0000-0000-000000000005', NULL, 'en'),

  ('e1000000-0000-0000-0000-000000000007',
   'REG-DEMO-007', 'Venkat Narayana',
   '1955-12-01', 69, 'Male',
   '7-1-58, Kukatpally, Hyderabad',
   'c1000000-0000-0000-0000-000000000006', NULL, 'te')
ON CONFLICT (id) DO NOTHING;

-- ── Discharge events ──────────────────────────────────────────
INSERT INTO discharge_events
  (id, patient_id, doctor_id, admission_date, discharge_date,
   primary_diagnosis, icd_code, secondary_diagnoses,
   procedures_performed, discharge_condition,
   instructions, warning_signs, activity_restrictions, dietary_instructions,
   simplified_en, simplified_hi,
   pipeline_status, created_at) VALUES

  -- Lakshmi Devi (DEMO)
  ('f1000000-0000-0000-0000-000000000001',
   'e1000000-0000-0000-0000-000000000001',
   'a0000000-0000-0000-0000-000000000001',
   NOW()::date - 10, NOW()::date - 7,
   'Type 2 Diabetes Mellitus with Peripheral Neuropathy',
   'E11.40',
   'Hypertension Stage 1',
   'HbA1c test, Fasting glucose, Nerve conduction study',
   'stable',
   'Continue Metformin 500mg twice daily after meals. Monitor blood sugar daily. Avoid sugar and refined carbs. Walk 30 minutes every morning.',
   'Return immediately if: severe dizziness, chest pain, blood sugar below 70 or above 300, numbness spreading to legs.',
   'Avoid strenuous exercise for 2 weeks. Light walking encouraged.',
   'Low glycaemic diet. Avoid white rice, sweets, fried foods. Eat more vegetables, whole grains.',
   'Dear Lakshmi, you have been discharged with diabetes and mild nerve pain. Take Metformin 500mg twice a day after eating. Check your sugar daily. Walk 30 minutes each morning. Eat vegetables and avoid sweets.',
   'प्रिय लक्ष्मी, आपको मधुमेह और हल्के नस दर्द के साथ छुट्टी दी गई है। मेटफॉर्मिन 500mg दिन में दो बार खाने के बाद लें।',
   'completed', NOW() - INTERVAL '7 days'),

  -- Ravi Kumar (same family)
  ('f1000000-0000-0000-0000-000000000002',
   'e1000000-0000-0000-0000-000000000002',
   'a0000000-0000-0000-0000-000000000002',
   NOW()::date - 20, NOW()::date - 17,
   'Hypertensive Heart Disease with Mild LVH',
   'I11.9',
   'Hyperlipidemia',
   'ECG, Echocardiogram, Lipid profile',
   'stable',
   'Take Amlodipine 5mg once daily in the morning. Take Atorvastatin 20mg at night. Monitor BP daily. Reduce salt intake.',
   'Return immediately if: chest pain, shortness of breath, sudden severe headache, BP above 180/110.',
   'No heavy lifting. Avoid stairs for one week.',
   'Low salt, low fat diet. Avoid pickles, papad, processed food.',
   'Dear Ravi, you have been discharged with high blood pressure affecting your heart. Take Amlodipine 5mg in the morning and Atorvastatin 20mg at night. Check your blood pressure daily.',
   NULL,
   'completed', NOW() - INTERVAL '17 days'),

  -- Mohammed Irfan
  ('f1000000-0000-0000-0000-000000000003',
   'e1000000-0000-0000-0000-000000000003',
   'a0000000-0000-0000-0000-000000000004',
   NOW()::date - 35, NOW()::date - 32,
   'Acute Gastroenteritis with Moderate Dehydration',
   'K52.9', NULL,
   'IV fluid replacement, Stool culture',
   'stable',
   'Oral rehydration for 48 hours. Start ORS solution. Avoid solid food for 24 hours then start bland diet.',
   'Return if vomiting does not stop after 24 hours, blood in stool, or high fever above 102F.',
   'Rest for 3 days.',
   'Clear fluids first, then rice, curd, banana. Avoid spicy food for 2 weeks.',
   NULL, NULL,
   'completed', NOW() - INTERVAL '32 days'),

  -- Priya Sharma
  ('f1000000-0000-0000-0000-000000000004',
   'e1000000-0000-0000-0000-000000000004',
   'a0000000-0000-0000-0000-000000000004',
   NOW()::date - 5, NOW()::date - 3,
   'Iron Deficiency Anaemia',
   'D50.9', NULL,
   'CBC, Serum ferritin, Peripheral smear',
   'stable',
   'Take Ferrous sulphate 200mg once daily on empty stomach. Take Vitamin C tablet with iron tablet. Get repeat CBC after 6 weeks.',
   'Return if extreme fatigue, breathlessness at rest, palpitations or swollen legs.',
   'Normal activity allowed. Avoid heavy exertion.',
   'Iron rich foods: spinach, beetroot, dates, jaggery, chicken. Avoid tea/coffee for 1 hour after iron tablet.',
   NULL, NULL,
   'completed', NOW() - INTERVAL '3 days'),

  -- Suresh Reddy
  ('f1000000-0000-0000-0000-000000000005',
   'e1000000-0000-0000-0000-000000000005',
   'a0000000-0000-0000-0000-000000000003',
   NOW()::date - 45, NOW()::date - 41,
   'Right Knee Osteoarthritis with Partial Tear',
   'M17.11', NULL,
   'X-ray knee, MRI knee, Intra-articular injection',
   'stable',
   'Take Diclofenac 50mg twice daily after meals for pain. Apply Volini gel three times daily. Physiotherapy 3 times per week.',
   'Return if knee becomes hot, swollen, or if pain is uncontrolled with medications.',
   'No climbing stairs for 2 weeks. Avoid squatting. Use walking stick.',
   'Anti-inflammatory diet. Avoid red meat. Include omega-3 rich foods.',
   NULL, NULL,
   'completed', NOW() - INTERVAL '41 days')
ON CONFLICT (id) DO NOTHING;

-- ── Medications prescribed ────────────────────────────────────
INSERT INTO medications_prescribed
  (id, discharge_id, drug_name, dose, frequency, duration_days, instructions) VALUES

  -- Lakshmi's medications
  ('0a000000-0000-0000-0000-000000000001', 'f1000000-0000-0000-0000-000000000001',
   'Metformin',     '500 mg', 'Twice daily after meals',    90,  'After breakfast and dinner'),
  ('0a000000-0000-0000-0000-000000000002', 'f1000000-0000-0000-0000-000000000001',
   'Amlodipine',    '5 mg',   'Once daily in morning',      90,  'After breakfast'),
  ('0a000000-0000-0000-0000-000000000003', 'f1000000-0000-0000-0000-000000000001',
   'Vitamin B12',   '500 mcg','Once daily',                 60,  'After any meal'),

  -- Ravi's medications
  ('0a000000-0000-0000-0000-000000000004', 'f1000000-0000-0000-0000-000000000002',
   'Amlodipine',    '5 mg',   'Once daily in morning',      90,  'After breakfast'),
  ('0a000000-0000-0000-0000-000000000005', 'f1000000-0000-0000-0000-000000000002',
   'Atorvastatin',  '20 mg',  'Once daily at night',        90,  'Before bedtime'),
  ('0a000000-0000-0000-0000-000000000006', 'f1000000-0000-0000-0000-000000000002',
   'Aspirin',       '75 mg',  'Once daily after breakfast',  90,  'After breakfast'),

  -- Irfan's medications
  ('0a000000-0000-0000-0000-000000000007', 'f1000000-0000-0000-0000-000000000003',
   'ORS Sachets',   '1 sachet', 'After every loose motion',  5,   'Dissolve in 200ml water'),
  ('0a000000-0000-0000-0000-000000000008', 'f1000000-0000-0000-0000-000000000003',
   'Ondansetron',   '4 mg',     'Three times daily',          3,  'For nausea, before meals'),

  -- Priya's medications
  ('0a000000-0000-0000-0000-000000000009', 'f1000000-0000-0000-0000-000000000004',
   'Ferrous Sulphate', '200 mg', 'Once daily on empty stomach', 60, '1 hour before breakfast'),
  ('0a000000-0000-0000-0000-000000000010', 'f1000000-0000-0000-0000-000000000004',
   'Vitamin C',        '500 mg', 'Once daily with iron tablet', 60, 'With iron tablet'),

  -- Suresh's medications
  ('0a000000-0000-0000-0000-000000000011', 'f1000000-0000-0000-0000-000000000005',
   'Diclofenac',    '50 mg',  'Twice daily after meals',    21,  'Strictly after meals'),
  ('0a000000-0000-0000-0000-000000000012', 'f1000000-0000-0000-0000-000000000005',
   'Pantoprazole',  '40 mg',  'Once daily before breakfast', 21, 'Gut protection with Diclofenac'),
  ('0a000000-0000-0000-0000-000000000013', 'f1000000-0000-0000-0000-000000000005',
   'Calcium + Vit D','500 mg', 'Once daily after dinner',   90,  'After dinner')
ON CONFLICT (id) DO NOTHING;

-- ── Invoices ──────────────────────────────────────────────────
INSERT INTO invoices
  (id, discharge_id, invoice_number,
   total_amount, paid_amount, balance, payment_status) VALUES
  ('0b000000-0000-0000-0000-000000000001', 'f1000000-0000-0000-0000-000000000001',
   'INV-DEMO-001', 18500, 10000, 8500, 'partial'),
  ('0b000000-0000-0000-0000-000000000002', 'f1000000-0000-0000-0000-000000000002',
   'INV-DEMO-002', 24000, 24000, 0,    'paid'),
  ('0b000000-0000-0000-0000-000000000003', 'f1000000-0000-0000-0000-000000000003',
   'INV-DEMO-003', 8200,  8200,  0,    'paid'),
  ('0b000000-0000-0000-0000-000000000004', 'f1000000-0000-0000-0000-000000000004',
   'INV-DEMO-004', 5500,  0,     5500, 'pending'),
  ('0b000000-0000-0000-0000-000000000005', 'f1000000-0000-0000-0000-000000000005',
   'INV-DEMO-005', 32000, 20000, 12000,'partial')
ON CONFLICT (id) DO NOTHING;

INSERT INTO invoice_items (id, invoice_id, description, quantity, rate, amount) VALUES
  -- Lakshmi's invoice
  ('0c000000-0000-0000-0000-000000000001','0b000000-0000-0000-0000-000000000001','Endocrinology Consultation',1,1500,1500),
  ('0c000000-0000-0000-0000-000000000002','0b000000-0000-0000-0000-000000000001','Room charges (3 days)',3,2000,6000),
  ('0c000000-0000-0000-0000-000000000003','0b000000-0000-0000-0000-000000000001','HbA1c Test',1,800,800),
  ('0c000000-0000-0000-0000-000000000004','0b000000-0000-0000-0000-000000000001','Nerve Conduction Study',1,3500,3500),
  ('0c000000-0000-0000-0000-000000000005','0b000000-0000-0000-0000-000000000001','Nursing charges',3,700,2100),
  ('0c000000-0000-0000-0000-000000000006','0b000000-0000-0000-0000-000000000001','Medications',1,4600,4600),
  -- Ravi's invoice
  ('0c000000-0000-0000-0000-000000000007','0b000000-0000-0000-0000-000000000002','Cardiology Consultation',1,2000,2000),
  ('0c000000-0000-0000-0000-000000000008','0b000000-0000-0000-0000-000000000002','Room charges (3 days)',3,2500,7500),
  ('0c000000-0000-0000-0000-000000000009','0b000000-0000-0000-0000-000000000002','Echocardiogram',1,5500,5500),
  ('0c000000-0000-0000-0000-000000000010','0b000000-0000-0000-0000-000000000002','ECG',1,500,500),
  ('0c000000-0000-0000-0000-000000000011','0b000000-0000-0000-0000-000000000002','Lipid Profile',1,700,700),
  ('0c000000-0000-0000-0000-000000000012','0b000000-0000-0000-0000-000000000002','Medications',1,7800,7800),
  -- Suresh's invoice
  ('0c000000-0000-0000-0000-000000000013','0b000000-0000-0000-0000-000000000005','Orthopaedics Consultation',1,1800,1800),
  ('0c000000-0000-0000-0000-000000000014','0b000000-0000-0000-0000-000000000005','MRI Knee',1,9500,9500),
  ('0c000000-0000-0000-0000-000000000015','0b000000-0000-0000-0000-000000000005','Intra-articular Injection',1,8500,8500),
  ('0c000000-0000-0000-0000-000000000016','0b000000-0000-0000-0000-000000000005','Physiotherapy (3 sessions)',3,2000,6000),
  ('0c000000-0000-0000-0000-000000000017','0b000000-0000-0000-0000-000000000005','Medications',1,6200,6200)
ON CONFLICT (id) DO NOTHING;

-- ── Appointments ──────────────────────────────────────────────
-- Historical (for ML training) + upcoming (for demo)
INSERT INTO appointments
  (id, patient_id, doctor_id, scheduled_at, appointment_type, status) VALUES

  -- Lakshmi: 2 attended, 1 no_show, 1 upcoming
  ('0d000000-0000-0000-0000-000000000001','e1000000-0000-0000-0000-000000000001',
   'a0000000-0000-0000-0000-000000000001', NOW() - INTERVAL '50 days', 'review',    'attended'),
  ('0d000000-0000-0000-0000-000000000002','e1000000-0000-0000-0000-000000000001',
   'a0000000-0000-0000-0000-000000000001', NOW() - INTERVAL '35 days', 'review',    'no_show'),
  ('0d000000-0000-0000-0000-000000000003','e1000000-0000-0000-0000-000000000001',
   'a0000000-0000-0000-0000-000000000001', NOW() - INTERVAL '18 days', 'lab',       'attended'),
  ('0d000000-0000-0000-0000-000000000004','e1000000-0000-0000-0000-000000000001',
   'a0000000-0000-0000-0000-000000000001', NOW() + INTERVAL '8 days',  'review',    'upcoming'),

  -- Ravi: 3 attended, 0 no_show, 1 upcoming
  ('0d000000-0000-0000-0000-000000000005','e1000000-0000-0000-0000-000000000002',
   'a0000000-0000-0000-0000-000000000002', NOW() - INTERVAL '55 days', 'review',    'attended'),
  ('0d000000-0000-0000-0000-000000000006','e1000000-0000-0000-0000-000000000002',
   'a0000000-0000-0000-0000-000000000002', NOW() - INTERVAL '35 days', 'review',    'attended'),
  ('0d000000-0000-0000-0000-000000000007','e1000000-0000-0000-0000-000000000002',
   'a0000000-0000-0000-0000-000000000002', NOW() - INTERVAL '15 days', 'lab',       'attended'),
  ('0d000000-0000-0000-0000-000000000008','e1000000-0000-0000-0000-000000000002',
   'a0000000-0000-0000-0000-000000000002', NOW() + INTERVAL '12 days', 'review',    'upcoming'),

  -- Mohammed Irfan: 1 attended, 2 no_show (HIGH RISK)
  ('0d000000-0000-0000-0000-000000000009','e1000000-0000-0000-0000-000000000003',
   'a0000000-0000-0000-0000-000000000004', NOW() - INTERVAL '60 days', 'review',    'attended'),
  ('0d000000-0000-0000-0000-000000000010','e1000000-0000-0000-0000-000000000003',
   'a0000000-0000-0000-0000-000000000004', NOW() - INTERVAL '40 days', 'review',    'no_show'),
  ('0d000000-0000-0000-0000-000000000011','e1000000-0000-0000-0000-000000000003',
   'a0000000-0000-0000-0000-000000000004', NOW() - INTERVAL '20 days', 'review',    'no_show'),
  ('0d000000-0000-0000-0000-000000000012','e1000000-0000-0000-0000-000000000003',
   'a0000000-0000-0000-0000-000000000004', NOW() + INTERVAL '6 days',  'review',    'upcoming'),

  -- Priya Sharma: 2 attended, 1 no_show, 1 upcoming
  ('0d000000-0000-0000-0000-000000000013','e1000000-0000-0000-0000-000000000004',
   'a0000000-0000-0000-0000-000000000004', NOW() - INTERVAL '48 days', 'review',    'attended'),
  ('0d000000-0000-0000-0000-000000000014','e1000000-0000-0000-0000-000000000004',
   'a0000000-0000-0000-0000-000000000004', NOW() - INTERVAL '28 days', 'no_show',   'no_show'),
  ('0d000000-0000-0000-0000-000000000015','e1000000-0000-0000-0000-000000000004',
   'a0000000-0000-0000-0000-000000000004', NOW() - INTERVAL '12 days', 'lab',       'attended'),
  ('0d000000-0000-0000-0000-000000000016','e1000000-0000-0000-0000-000000000004',
   'a0000000-0000-0000-0000-000000000004', NOW() + INTERVAL '4 days',  'review',    'upcoming'),

  -- Suresh Reddy: 3 attended, 0 no_show (LOW RISK)
  ('0d000000-0000-0000-0000-000000000017','e1000000-0000-0000-0000-000000000005',
   'a0000000-0000-0000-0000-000000000003', NOW() - INTERVAL '56 days', 'review',    'attended'),
  ('0d000000-0000-0000-0000-000000000018','e1000000-0000-0000-0000-000000000005',
   'a0000000-0000-0000-0000-000000000003', NOW() - INTERVAL '38 days', 'procedure', 'attended'),
  ('0d000000-0000-0000-0000-000000000019','e1000000-0000-0000-0000-000000000005',
   'a0000000-0000-0000-0000-000000000003', NOW() - INTERVAL '16 days', 'review',    'attended'),
  ('0d000000-0000-0000-0000-000000000020','e1000000-0000-0000-0000-000000000005',
   'a0000000-0000-0000-0000-000000000003', NOW() + INTERVAL '14 days', 'review',    'upcoming'),

  -- Anitha Rao: 1 attended, 2 no_show (HIGH RISK)
  ('0d000000-0000-0000-0000-000000000021','e1000000-0000-0000-0000-000000000006',
   'a0000000-0000-0000-0000-000000000005', NOW() - INTERVAL '52 days', 'review',    'attended'),
  ('0d000000-0000-0000-0000-000000000022','e1000000-0000-0000-0000-000000000006',
   'a0000000-0000-0000-0000-000000000005', NOW() - INTERVAL '32 days', 'review',    'no_show'),
  ('0d000000-0000-0000-0000-000000000023','e1000000-0000-0000-0000-000000000006',
   'a0000000-0000-0000-0000-000000000005', NOW() - INTERVAL '14 days', 'review',    'no_show'),
  ('0d000000-0000-0000-0000-000000000024','e1000000-0000-0000-0000-000000000006',
   'a0000000-0000-0000-0000-000000000005', NOW() + INTERVAL '5 days',  'review',    'upcoming'),

  -- Venkat Narayana: 1 attended, 1 no_show (MEDIUM RISK)
  ('0d000000-0000-0000-0000-000000000025','e1000000-0000-0000-0000-000000000007',
   'a0000000-0000-0000-0000-000000000005', NOW() - INTERVAL '44 days', 'review',    'attended'),
  ('0d000000-0000-0000-0000-000000000026','e1000000-0000-0000-0000-000000000007',
   'a0000000-0000-0000-0000-000000000005', NOW() - INTERVAL '22 days', 'review',    'no_show'),
  ('0d000000-0000-0000-0000-000000000027','e1000000-0000-0000-0000-000000000007',
   'a0000000-0000-0000-0000-000000000005', NOW() + INTERVAL '10 days', 'review',    'upcoming')
ON CONFLICT (id) DO NOTHING;

-- ── Reminder logs (training data for no-show predictor) ───────
INSERT INTO reminder_logs
  (id, patient_id, appointment_id, reminder_type, sent_at, outcome) VALUES
  ('0f000000-0000-0000-0000-000000000001','e1000000-0000-0000-0000-000000000001','0d000000-0000-0000-0000-000000000001','24h', NOW()-INTERVAL '51 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000002','e1000000-0000-0000-0000-000000000001','0d000000-0000-0000-0000-000000000002','24h', NOW()-INTERVAL '36 days','no_show'),
  ('0f000000-0000-0000-0000-000000000003','e1000000-0000-0000-0000-000000000001','0d000000-0000-0000-0000-000000000002','2h',  NOW()-INTERVAL '35 days','no_show'),
  ('0f000000-0000-0000-0000-000000000004','e1000000-0000-0000-0000-000000000001','0d000000-0000-0000-0000-000000000003','24h', NOW()-INTERVAL '19 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000005','e1000000-0000-0000-0000-000000000002','0d000000-0000-0000-0000-000000000005','24h', NOW()-INTERVAL '56 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000006','e1000000-0000-0000-0000-000000000002','0d000000-0000-0000-0000-000000000006','24h', NOW()-INTERVAL '36 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000007','e1000000-0000-0000-0000-000000000002','0d000000-0000-0000-0000-000000000007','24h', NOW()-INTERVAL '16 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000008','e1000000-0000-0000-0000-000000000003','0d000000-0000-0000-0000-000000000009','24h', NOW()-INTERVAL '61 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000009','e1000000-0000-0000-0000-000000000003','0d000000-0000-0000-0000-000000000010','24h', NOW()-INTERVAL '41 days','no_show'),
  ('0f000000-0000-0000-0000-000000000010','e1000000-0000-0000-0000-000000000003','0d000000-0000-0000-0000-000000000011','7d',  NOW()-INTERVAL '27 days','no_show'),
  ('0f000000-0000-0000-0000-000000000011','e1000000-0000-0000-0000-000000000003','0d000000-0000-0000-0000-000000000011','24h', NOW()-INTERVAL '21 days','no_show'),
  ('0f000000-0000-0000-0000-000000000012','e1000000-0000-0000-0000-000000000004','0d000000-0000-0000-0000-000000000013','24h', NOW()-INTERVAL '49 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000013','e1000000-0000-0000-0000-000000000004','0d000000-0000-0000-0000-000000000014','24h', NOW()-INTERVAL '29 days','no_show'),
  ('0f000000-0000-0000-0000-000000000014','e1000000-0000-0000-0000-000000000004','0d000000-0000-0000-0000-000000000015','24h', NOW()-INTERVAL '13 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000015','e1000000-0000-0000-0000-000000000005','0d000000-0000-0000-0000-000000000017','24h', NOW()-INTERVAL '57 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000016','e1000000-0000-0000-0000-000000000005','0d000000-0000-0000-0000-000000000018','24h', NOW()-INTERVAL '39 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000017','e1000000-0000-0000-0000-000000000005','0d000000-0000-0000-0000-000000000019','24h', NOW()-INTERVAL '17 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000018','e1000000-0000-0000-0000-000000000006','0d000000-0000-0000-0000-000000000021','24h', NOW()-INTERVAL '53 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000019','e1000000-0000-0000-0000-000000000006','0d000000-0000-0000-0000-000000000022','24h', NOW()-INTERVAL '33 days','no_show'),
  ('0f000000-0000-0000-0000-000000000020','e1000000-0000-0000-0000-000000000006','0d000000-0000-0000-0000-000000000023','7d',  NOW()-INTERVAL '21 days','no_show'),
  ('0f000000-0000-0000-0000-000000000021','e1000000-0000-0000-0000-000000000006','0d000000-0000-0000-0000-000000000023','24h', NOW()-INTERVAL '15 days','no_show'),
  ('0f000000-0000-0000-0000-000000000022','e1000000-0000-0000-0000-000000000007','0d000000-0000-0000-0000-000000000025','24h', NOW()-INTERVAL '45 days','showed_up'),
  ('0f000000-0000-0000-0000-000000000023','e1000000-0000-0000-0000-000000000007','0d000000-0000-0000-0000-000000000026','24h', NOW()-INTERVAL '23 days','no_show')
ON CONFLICT (id) DO NOTHING;

-- ── WhatsApp messages (demo conversation for Lakshmi) ─────────
INSERT INTO whatsapp_messages
  (id, phone_number, patient_id, direction, content, message_type, status, sent_at) VALUES

  ('11000000-0000-0000-0000-000000000001','+917801081329','e1000000-0000-0000-0000-000000000001',
   'outbound','Hello! Your discharge documents from City General Hospital are ready. Patient: *Lakshmi Devi*. Next Appointment: Dr. Anand Kumar — 8 days from now.','text','sent', NOW()-INTERVAL '7 days'),

  ('11000000-0000-0000-0000-000000000002','+917801081329','e1000000-0000-0000-0000-000000000001',
   'outbound','[PDF] Discharge_Summary_Lakshmi_Devi.pdf','document','sent', NOW()-INTERVAL '7 days' + INTERVAL '30 seconds'),

  ('11000000-0000-0000-0000-000000000003','+917801081329','e1000000-0000-0000-0000-000000000001',
   'outbound','[PDF] Invoice_INV-DEMO-001.pdf — Balance due: ₹8,500','document','sent', NOW()-INTERVAL '7 days' + INTERVAL '45 seconds'),

  ('11000000-0000-0000-0000-000000000004','+917801081329','e1000000-0000-0000-0000-000000000001',
   'inbound','Thank you doctor. I received the documents.','text','received', NOW()-INTERVAL '6 days' - INTERVAL '20 hours'),

  ('11000000-0000-0000-0000-000000000005','+917801081329','e1000000-0000-0000-0000-000000000001',
   'outbound','Hi Lakshmi! How are you feeling after your discharge? Please rate your experience at City General Hospital:

1. Poor
2. Okay
3. Good
4. Excellent

Reply with a number to select.','text','sent', NOW()-INTERVAL '6 days'),

  ('11000000-0000-0000-0000-000000000006','+917801081329','e1000000-0000-0000-0000-000000000001',
   'inbound','3','text','received', NOW()-INTERVAL '6 days' + INTERVAL '2 hours'),

  ('11000000-0000-0000-0000-000000000007','+917801081329','e1000000-0000-0000-0000-000000000001',
   'outbound','Thank you for your kind feedback! Is there anything specific you''d like to share? (Or type SKIP to continue.)','text','sent', NOW()-INTERVAL '6 days' + INTERVAL '2 hours' + INTERVAL '5 seconds'),

  ('11000000-0000-0000-0000-000000000008','+917801081329','e1000000-0000-0000-0000-000000000001',
   'inbound','The bill amount is a bit high. Can someone explain the charges?','text','received', NOW()-INTERVAL '5 days'),

  ('11000000-0000-0000-0000-000000000009','+917801081329','e1000000-0000-0000-0000-000000000001',
   'outbound','We have noted your concern about the bill. Your reference number is *#F1000000*. Our billing team will contact you within 24 hours. Thank you for helping us improve.','text','sent', NOW()-INTERVAL '5 days' + INTERVAL '10 seconds'),

  ('11000000-0000-0000-0000-000000000010','+917801081329','e1000000-0000-0000-0000-000000000001',
   'outbound','Reminder for Lakshmi:

*Doctor:* Dr. Anand Kumar
*Department:* Endocrinology
*Date & Time:* Tomorrow at 10:30 AM

Reply CONFIRM to confirm or RESCHEDULE to change.','text','sent', NOW()-INTERVAL '1 day'),

  ('11000000-0000-0000-0000-000000000011','+917801081329','e1000000-0000-0000-0000-000000000001',
   'inbound','confirm','text','received', NOW()-INTERVAL '23 hours'),

  ('11000000-0000-0000-0000-000000000012','+917801081329','e1000000-0000-0000-0000-000000000001',
   'outbound','Great! Your appointment is confirmed. See you then! 👍','text','sent', NOW()-INTERVAL '23 hours' + INTERVAL '5 seconds'),

  -- Ravi Kumar messages (same number, family card)
  ('11000000-0000-0000-0000-000000000013','+917801081329','e1000000-0000-0000-0000-000000000002',
   'outbound','Hello! Your discharge documents from City General Hospital are ready. Patient: *Ravi Kumar*. Next Appointment: Dr. Priya Sharma — 12 days from now.','text','sent', NOW()-INTERVAL '17 days'),

  ('11000000-0000-0000-0000-000000000014','+917801081329','e1000000-0000-0000-0000-000000000002',
   'inbound','Received. The service was very good. Thank you.','text','received', NOW()-INTERVAL '16 days'),

  -- Mohammed Irfan messages (high risk — no-shows)
  ('11000000-0000-0000-0000-000000000015','+919876543210','e1000000-0000-0000-0000-000000000003',
   'outbound','Hi Irfan, we noticed you missed your appointment with Dr. Sunita Rao on '
   || (NOW()-INTERVAL '20 days')::date::text
   || '. We hope you are doing well!

Available slots to reschedule:
1. In 6 days - 11:00 AM
2. In 8 days - 3:00 PM
3. In 10 days - 9:30 AM

Reply with a number, or CALL if you need assistance.','text','sent', NOW()-INTERVAL '19 days' - INTERVAL '22 hours'),

  ('11000000-0000-0000-0000-000000000016','+919876543210','e1000000-0000-0000-0000-000000000003',
   'inbound','Sorry, I was out of town. Can we do next week?','text','received', NOW()-INTERVAL '18 days'),

  -- Priya Sharma messages
  ('11000000-0000-0000-0000-000000000017','+919988776655','e1000000-0000-0000-0000-000000000004',
   'outbound','Hi Priya! How are you feeling after your discharge? Please rate your experience:

1. Poor
2. Okay
3. Good
4. Excellent','text','sent', NOW()-INTERVAL '2 days'),

  ('11000000-0000-0000-0000-000000000018','+919988776655','e1000000-0000-0000-0000-000000000004',
   'inbound','4','text','received', NOW()-INTERVAL '2 days' + INTERVAL '3 hours'),

  ('11000000-0000-0000-0000-000000000019','+919988776655','e1000000-0000-0000-0000-000000000004',
   'outbound','Wonderful! Thank you for your feedback, Priya. Take care and see you at your next appointment. 🙏','text','sent', NOW()-INTERVAL '2 days' + INTERVAL '3 hours' + INTERVAL '5 seconds'),

  -- Messages for analytics volume (spread over last 14 days)
  ('11000000-0000-0000-0000-000000000020','+918877665544','e1000000-0000-0000-0000-000000000005',
   'outbound','Reminder for Suresh: Dr. Ravi Reddy — in 2 days at 2:00 PM. Reply CONFIRM or RESCHEDULE.','text','sent', NOW()-INTERVAL '12 days'),
  ('11000000-0000-0000-0000-000000000021','+918877665544','e1000000-0000-0000-0000-000000000005',
   'inbound','confirm','text','received', NOW()-INTERVAL '12 days' + INTERVAL '1 hour'),
  ('11000000-0000-0000-0000-000000000022','+917766554433','e1000000-0000-0000-0000-000000000006',
   'outbound','Hi Anitha, we noticed you missed your appointment. Would you like to reschedule?','text','sent', NOW()-INTERVAL '14 days'),
  ('11000000-0000-0000-0000-000000000023','+917766554433','e1000000-0000-0000-0000-000000000006',
   'inbound','Yes please, what slots are available?','text','received', NOW()-INTERVAL '13 days'),
  ('11000000-0000-0000-0000-000000000024','+916655443322','e1000000-0000-0000-0000-000000000007',
   'outbound','Reminder: Venkat — Dr. Kiran Babu, Neurology — in 10 days.','text','sent', NOW()-INTERVAL '9 days'),
  ('11000000-0000-0000-0000-000000000025','+916655443322','e1000000-0000-0000-0000-000000000007',
   'inbound','Ok noted thank you','text','received', NOW()-INTERVAL '9 days' + INTERVAL '2 hours'),
  ('11000000-0000-0000-0000-000000000026','+917801081329','e1000000-0000-0000-0000-000000000001',
   'outbound','Hi Lakshmi! Your appointment with Dr. Anand Kumar is in 2 hours. See you soon!','text','sent', NOW()-INTERVAL '4 days'),
  ('11000000-0000-0000-0000-000000000027','+919876543210','e1000000-0000-0000-0000-000000000003',
   'outbound','Reminder for Mohammed: Dr. Sunita Rao — in 6 days at 11:00 AM.','text','sent', NOW()-INTERVAL '5 days'),
  ('11000000-0000-0000-0000-000000000028','+918877665544','e1000000-0000-0000-0000-000000000005',
   'outbound','Hi Suresh! How are you feeling? Please rate your experience:

1. Poor  2. Okay  3. Good  4. Excellent','text','sent', NOW()-INTERVAL '3 days'),
  ('11000000-0000-0000-0000-000000000029','+918877665544','e1000000-0000-0000-0000-000000000005',
   'inbound','2 - okay but waiting time was too long','text','received', NOW()-INTERVAL '3 days' + INTERVAL '4 hours'),
  ('11000000-0000-0000-0000-000000000030','+917766554433','e1000000-0000-0000-0000-000000000006',
   'outbound','Reminder for Anitha: Dr. Kiran Babu — in 5 days at 10:00 AM.','text','sent', NOW()-INTERVAL '2 days')
ON CONFLICT (id) DO NOTHING;

-- ── Feedback responses ────────────────────────────────────────
INSERT INTO feedback_responses
  (id, patient_id, discharge_id, trigger_type, rating, sentiment_label, raw_text) VALUES
  ('12000000-0000-0000-0000-000000000001','e1000000-0000-0000-0000-000000000001',
   'f1000000-0000-0000-0000-000000000001','post_discharge', 3, 'neutral',
   'The bill amount is a bit high. Can someone explain the charges?'),
  ('12000000-0000-0000-0000-000000000002','e1000000-0000-0000-0000-000000000002',
   'f1000000-0000-0000-0000-000000000002','post_discharge', 4, 'positive',
   'The service was very good. Thank you.'),
  ('12000000-0000-0000-0000-000000000003','e1000000-0000-0000-0000-000000000004',
   'f1000000-0000-0000-0000-000000000004','post_discharge', 4, 'positive',
   NULL),
  ('12000000-0000-0000-0000-000000000004','e1000000-0000-0000-0000-000000000005',
   'f1000000-0000-0000-0000-000000000005','post_discharge', 2, 'negative',
   'Okay but waiting time was too long'),
  ('12000000-0000-0000-0000-000000000005','e1000000-0000-0000-0000-000000000006',
   NULL, 'post_discharge', 1, 'negative',
   'The nurse was not responsive at night. I had to wait 30 minutes for pain medication.'),
  ('12000000-0000-0000-0000-000000000006','e1000000-0000-0000-0000-000000000007',
   NULL, 'post_discharge', 3, 'neutral',
   'Doctors are good but facilities could be cleaner')
ON CONFLICT (id) DO NOTHING;

-- ── Complaints ────────────────────────────────────────────────
INSERT INTO complaints
  (id, patient_id, category, urgency_flag, status, raw_text, summary_text, created_at) VALUES
  ('14000000-0000-0000-0000-000000000001','e1000000-0000-0000-0000-000000000001',
   'billing', FALSE, 'open',
   'The bill amount is a bit high. Can someone explain the charges?',
   'Patient queries high bill amount and requests itemised explanation.',
   NOW()-INTERVAL '5 days'),
  ('14000000-0000-0000-0000-000000000002','e1000000-0000-0000-0000-000000000006',
   'staff', FALSE, 'open',
   'The nurse was not responsive at night. I had to wait 30 minutes for pain medication.',
   'Night nurse unresponsive — 30 min wait for pain medication.',
   NOW()-INTERVAL '3 days'),
  ('14000000-0000-0000-0000-000000000003','e1000000-0000-0000-0000-000000000005',
   'facility', FALSE, 'resolved',
   'Waiting time was too long in outpatient section.',
   'Long OPD wait time reported.',
   NOW()-INTERVAL '10 days'),
  ('14000000-0000-0000-0000-000000000004','e1000000-0000-0000-0000-000000000007',
   'facility', FALSE, 'open',
   'Facilities could be cleaner especially the bathrooms.',
   'Cleanliness concern in patient bathrooms.',
   NOW()-INTERVAL '2 days'),
  ('14000000-0000-0000-0000-000000000005','e1000000-0000-0000-0000-000000000003',
   'billing', FALSE, 'resolved',
   'Why was I charged for a test I was not informed about?',
   'Patient not informed about a diagnostic test that was charged.',
   NOW()-INTERVAL '20 days'),
  ('14000000-0000-0000-0000-000000000006','e1000000-0000-0000-0000-000000000004',
   'billing', FALSE, 'open',
   'Insurance deduction was not applied correctly on my bill.',
   'Insurance deduction discrepancy on invoice.',
   NOW()-INTERVAL '1 day')
ON CONFLICT (id) DO NOTHING;
