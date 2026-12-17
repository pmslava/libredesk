package conversation

import (
	"testing"

	amodels "github.com/abhinavxd/libredesk/internal/automation/models"
	"github.com/stretchr/testify/require"
)

func TestClearAutomatedSubject(t *testing.T) {
	m, conv, actor := automationActionFixture(t, "clear_automated_subject")
	action := amodels.RuleAction{Type: amodels.ActionSetSubject, Value: []string{"Updated"}}
	require.NoError(t, m.ApplyAction(action, conv, actor))
	require.NoError(t, m.UpdateConversationSubject(conv.UUID, "", actor))
	fresh, err := m.GetConversation(0, conv.UUID, "")
	require.NoError(t, err)
	require.False(t, fresh.Subject.Valid)
}
