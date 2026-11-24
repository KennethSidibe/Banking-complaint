# Agent capabilities

This list provides all the methods agent is allowed to do : 

## Can Read

- complaint by id, only allowed complaint
- specific policy documents
- complaint status history
- search policies document
- customer information with sensitive information masked (fN, lN, email, phone, date_created)
- customer's account with sensitive information masked (accountNum, acId)
- fee associated with transaction
- policy section
- service requests of the customer linked to the complaint
- Transactions only specific to customer


## Produces

- recommendation

## Never does

- approves review decisions
- writes audit log
- reads the audit log
- make changes to audit log
- creates investigation
- makes edits to investigation
- writes review_decision
- reveal unmasked personal information
- change complaint status
- read other complaints
- invent a fact
- write to the database directly

## Input 

- Complaint ID
- Analyst ID

## Failures

- Malformed data : agent stops and states clearly, Malformed Data, stopping