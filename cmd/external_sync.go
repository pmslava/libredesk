package main

import (
	"encoding/json"
	"strings"

	umodels "github.com/abhinavxd/libredesk/internal/user/models"
)

// externalSyncValues is the identity these claims supply, in the shape stored in users.external_sync.
func (c Claims) externalSyncValues() map[string]string {
	values := map[string]string{
		umodels.ExternalSyncFirstName: c.FirstName,
		umodels.ExternalSyncLastName:  c.LastName,
		// The desk stores a contact's email lowercased and trimmed; record it the same way so the
		// next exchange compares the record against the value the contact actually holds.
		umodels.ExternalSyncEmail:            strings.ToLower(strings.TrimSpace(c.Email)),
		umodels.ExternalSyncPhoneNumber:      c.PhoneNumber,
		umodels.ExternalSyncPhoneCountryCode: c.PhoneNumberCountryCode,
	}
	for field, value := range values {
		if value == "" {
			delete(values, field)
		}
	}
	return values
}

// externalSyncRecord is externalSyncValues encoded for a new contact's external_sync column.
func (c Claims) externalSyncRecord(app *App) json.RawMessage {
	record, err := json.Marshal(c.externalSyncValues())
	if err != nil {
		app.lo.Error("error encoding external sync record", "external_user_id", c.ExternalUserID, "error", err)
		return json.RawMessage("{}")
	}
	return record
}
