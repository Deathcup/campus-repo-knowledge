export const fetchUpgradeTasks = () => client.get('/api/v1/upgrades/tasks')
export const triggerBatchUpgrade = (payload: unknown) => client.post('/api/v1/upgrades/batch', payload)
