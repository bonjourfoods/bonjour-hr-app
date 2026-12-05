# Suggested requirements for each document type. HR edits the [placeholders] and adds/removes lines.
TEMPLATES = {
"Offer Letter": """Offer of employment to the candidate.
Position: [job title], Department: [department], Location: Lahore.
Proposed joining date: [joining date].
Monthly gross salary: [amount] PKR, with benefits as per company policy.
Probation period: [3 months]. Working hours: [hours and days].
Offer is subject to submission of documents (CNIC copy, educational certificates, experience letters) and a satisfactory background check.
Ask the candidate to sign and return a copy to confirm acceptance by [date].""",

"Appointment Letter": """Formal appointment letter confirming employment.
Position: [job title], Department: [department], reporting to [manager's designation].
Date of appointment: [date]. Probation: [3 months], confirmation in writing after satisfactory performance.
Monthly gross salary: [amount] PKR, paid at month end by bank transfer.
Include working hours, leave entitlement as per company policy, notice period of [30 days], and a confidentiality clause.""",

"Joining Letter": """Welcome and joining instructions for the new employee.
Position: [job title], Department: [department].
Reporting date and time: [date, time], reporting to [person/designation].
Documents to bring: original CNIC, educational certificates, experience letters, passport-size photographs, bank account details.
Mention the working hours and the dress code/safety rules of the factory.""",

"Experience Certificate": """Experience certificate for a former employee.
Employee served as [designation] in the [department] department from [joining date] to [last working date].
Briefly confirm that the employee's conduct and performance were [satisfactory/good/excellent] and that they are leaving on [resignation / completion of contract].
Wish the employee success in future endeavours. Issued on request of the employee.""",

"Salary Certificate": """Salary certificate for an employee.
Confirm that the employee is working as [designation] in [department] since [joining date].
Current monthly gross salary: [amount] PKR (breakdown: basic [amount], allowances [amount]).
Issued upon the employee's request for [purpose: bank / visa / embassy / other], without any liability on the company.""",

"Warning Letter": """Warning letter to an employee.
Reason: [describe the issue, e.g. repeated late arrival / unauthorised absence / violation of safety rules] on [dates].
Mention that previous verbal reminders were given on [dates] (if applicable).
Expect immediate improvement in conduct/attendance.
State that further violation may lead to stricter disciplinary action as per company policy, up to termination.
Copy to the personal file.""",

"Show Cause Notice": """Show cause notice to an employee.
Allegation: [describe the misconduct, with dates and details].
Ask the employee to submit a written explanation within [2] working days explaining why disciplinary action should not be taken.
State that failure to respond within the given time will be treated as having no defence, and the company may proceed as per its policy.""",

"Explanation Request": """Letter asking an employee for a written explanation.
Matter: [describe the incident, date and time].
Ask the employee to explain the matter in writing within [2] working days to HR.
Clarify that this is a request for explanation only and no final decision has been made.""",

"Leave Application": """Leave application from the employee to the manager/HR.
Type of leave: [annual / sick / casual / unpaid].
Leave from [start date] to [end date], total [number] days. Resume duty on [date].
Reason: [brief reason].
Handover arrangement during absence: [name].
Request approval of the leave.""",

"Leave Approval Letter": """Letter approving the leave of an employee.
Leave type: [type], from [start date] to [end date] ([number] days), resuming duty on [date].
Leave balance after this leave: [number] days.
Ask the employee to hand over pending work to [name] before leaving.""",

"Promotion Letter": """Promotion letter congratulating the employee.
Promoted from [old designation] to [new designation] effective [date], in recognition of good performance and dedication.
New monthly gross salary: [amount] PKR (if applicable). Reporting to: [designation].
All other terms and conditions of employment remain unchanged.""",

"Salary Increment Letter": """Salary increment letter.
Increment of [amount / percentage] per month effective [date], in recognition of good performance during [year].
Revised monthly gross salary: [amount] PKR.
Encourage the employee to keep up the performance. All other terms remain unchanged.""",

"Transfer Letter": """Transfer letter.
Employee is transferred from [current department/location] to [new department/location] effective [date].
New designation (if any): [designation], reporting to [person].
Ask the employee to complete handover to [name] by [date] and report to the new place on [date].
All other terms and conditions remain unchanged.""",

"Resignation Acceptance": """Letter accepting the employee's resignation.
Resignation dated [date] is accepted. Last working day: [date], after serving the notice period of [30 days].
Ask the employee to complete handover, return company property (ID card, uniform, laptop, keys) and complete clearance with HR and Accounts.
Final settlement will be processed as per company policy after clearance. Thank the employee for their services.""",

"Termination Letter": """Termination of employment letter.
Employment is terminated effective [date].
Reason: [state the reason, e.g. repeated misconduct after warnings / redundancy / end of contract].
Mention the notice or payment in lieu of notice: [details].
Ask the employee to return company property and complete clearance. Final dues will be paid as per company policy and applicable law.""",

"Employment Agreement": """Full-time employment agreement between Bonjour (Employer) and the employee.
Position: [job title], Department: [department], based at Lahore.
Start date: [date]. Probation: [3 months], confirmation in writing.
Salary: [amount] PKR per month, paid by bank transfer at month end. Other benefits as per company policy.
Working hours: [hours per day], [days per week]. Leave as per company policy and applicable Pakistani labour law.
Notice period: [30 days] after confirmation, [7 days] during probation.
Include clauses on duties, confidentiality, conflict of interest, company property, code of conduct, termination, dispute resolution and governing law (Pakistan, courts of Lahore).
Include signature blocks for Employer and Employee with date and witness lines.""",

"Non-Disclosure Agreement": """Non-disclosure agreement between Bonjour and the employee.
Define confidential information (recipes, formulations, supplier and customer data, pricing, production processes, business plans).
Employee must not disclose or use it except for company work, during and for [2] years after employment.
Include return of materials, remedies for breach, and governing law (Pakistan, courts of Lahore).
Include signature blocks with date and witness lines.""",

"No Objection Certificate": """No Objection Certificate (NOC) for an employee.
Confirm that the employee works as [designation] in [department] since [date].
The company has no objection to [purpose: visa application / higher studies / travel / opening of a bank account] from [date] to [date].
Issued on the employee's request without any liability on the company.""",

"Employment Verification Letter": """Employment verification letter addressed to [organisation / "To whom it may concern"].
Confirm that [employee name] is / was employed as [designation] in [department] from [joining date] to [date / present].
Confirm the employment status (permanent / contract) and that the information is correct as per company records.
Issued on request for [purpose].""",

"Other (describe below)": """Describe the document you need. Include: who it is for, the purpose, key dates and facts, and anything that must appear in the document.""",
}

URDU_TITLES = {
"Offer Letter": "پیشکش نامہ ملازمت", "Appointment Letter": "تقرری نامہ", "Joining Letter": "جوائننگ لیٹر",
"Experience Certificate": "تجربہ سرٹیفکیٹ", "Salary Certificate": "تنخواہ سرٹیفکیٹ", "Warning Letter": "انتباہی خط",
"Show Cause Notice": "اظہارِ وجوہ نوٹس", "Explanation Request": "وضاحت طلبی کا خط", "Leave Application": "رخصت کی درخواست",
"Leave Approval Letter": "منظوریِ رخصت", "Promotion Letter": "ترقی کا خط", "Salary Increment Letter": "اضافۂ تنخواہ کا خط",
"Transfer Letter": "تبادلے کا خط", "Resignation Acceptance": "منظوریِ استعفیٰ", "Termination Letter": "خاتمۂ ملازمت کا خط",
"Employment Agreement": "ملازمت کا معاہدہ", "Non-Disclosure Agreement": "رازداری کا معاہدہ",
"No Objection Certificate": "عدم اعتراض سرٹیفکیٹ", "Employment Verification Letter": "ملازمت کی تصدیق کا خط",
"Other (describe below)": "",
}
