// Clean Dashboard Component without heat map
const DashboardContentClean = ({ stats, departmentBreakdown }) => {
  const getRiskLevelColor = (level) => {
    switch (level) {
      case 'high': return 'bg-red-500';
      case 'medium': return 'bg-yellow-500';
      case 'low': return 'bg-green-500';
      default: return 'bg-gray-500';
    }
  };

  if (!stats) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6 mb-8">
        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">R</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Total Risks</p>
              <p className="text-2xl font-bold text-gray-900">{stats.total_risks}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-red-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">H</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">High Risks</p>
              <p className="text-2xl font-bold text-gray-900">{stats.high_risks}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-yellow-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">M</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Medium Risks</p>
              <p className="text-2xl font-bold text-gray-900">{stats.medium_risks}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-orange-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">A</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Overdue Actions</p>
              <p className="text-2xl font-bold text-gray-900">{stats.overdue_actions}</p>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-lg shadow-md">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="w-8 h-8 bg-purple-500 rounded-full flex items-center justify-center">
                <span className="text-white font-bold text-sm">Σ</span>
              </div>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Aggregate Risk Score by Currency</p>
              <div className="space-y-1">
                {stats.aggregate_by_currency && Object.entries(stats.aggregate_by_currency).map(([currency, amount]) => {
                  if (amount > 0) {
                    const currencySymbols = {
                      'amount_usd': '$',
                      'amount_eur': '€',
                      'amount_tl': '₺',
                      'amount_rub': '₽',
                      'amount': ''
                    };
                    const currencyNames = {
                      'amount_usd': 'USD',
                      'amount_eur': 'EUR', 
                      'amount_tl': 'TL',
                      'amount_rub': 'RUB',
                      'amount': ''
                    };
                    return (
                      <div key={currency} className="text-sm">
                        <span className="font-medium text-purple-600">
                          {currencySymbols[currency]}{amount.toLocaleString()} {currencyNames[currency]}
                        </span>
                      </div>
                    );
                  }
                  return null;
                })}
                {(!stats.aggregate_by_currency || Object.values(stats.aggregate_by_currency).every(v => v === 0)) && (
                  <div className="text-sm text-gray-500">
                    No amount-based risks
                  </div>
                )}
              </div>
              <p className="text-xs text-gray-400 mt-1">Amount-based exposure by currency</p>
            </div>
          </div>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        {/* Risks by Category */}
        <div className="bg-white p-6 rounded-lg shadow-md">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">Risks by Category</h3>
          <div className="space-y-2">
            {[
              { name: 'Financial', count: stats.risks_by_category.financial, color: 'bg-blue-500' },
              { name: 'Operational', count: stats.risks_by_category.operational, color: 'bg-green-500' },
              { name: 'Market', count: stats.risks_by_category.market, color: 'bg-yellow-500' },
              { name: 'Compliance Reputational', count: stats.risks_by_category.compliance_reputational, color: 'bg-red-500' },
              { name: 'Strategic', count: stats.risks_by_category.strategic, color: 'bg-purple-500' },
              { name: 'External', count: stats.risks_by_category.external, color: 'bg-gray-500' }
            ].map((category) => (
              <div key={category.name} className="flex items-center justify-between">
                <div className="flex items-center">
                  <div className={`w-3 h-3 rounded-full ${category.color} mr-3`}></div>
                  <span className="text-sm text-gray-600">{category.name}</span>
                </div>
                <span className="text-sm font-medium text-gray-900">{category.count}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Risks by Status */}
        <div className="bg-white p-6 rounded-lg shadow-md">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">Risks by Status</h3>
          <div className="space-y-2">
            {[
              { name: 'Active', count: stats.risks_by_status.active, color: 'bg-red-500' },
              { name: 'Mitigated', count: stats.risks_by_status.mitigated, color: 'bg-yellow-500' },
              { name: 'Closed', count: stats.risks_by_status.closed, color: 'bg-green-500' },
              { name: 'Monitoring', count: stats.risks_by_status.monitoring, color: 'bg-blue-500' }
            ].map((status) => (
              <div key={status.name} className="flex items-center justify-between">
                <div className="flex items-center">
                  <div className={`w-3 h-3 rounded-full ${status.color} mr-3`}></div>
                  <span className="text-sm text-gray-600">{status.name}</span>
                </div>
                <span className="text-sm font-medium text-gray-900">{status.count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Department Breakdown */}
      {departmentBreakdown && departmentBreakdown.departments && departmentBreakdown.departments.length > 0 && (
        <div className="bg-white p-6 rounded-lg shadow-md mb-8">
          <div className="mb-4">
            <h3 className="text-lg font-semibold text-gray-800">Risk Score Breakdown by Department</h3>
            <p className="text-sm text-gray-600 mt-1">Data sourced from Risk Register using "Related Department" field</p>
            <div className="mt-2 flex items-center">
              <span className="text-sm font-medium text-purple-600">
                Total Aggregate Score: {departmentBreakdown.total_aggregate_score.toFixed(1)}
              </span>
              <span className="ml-2 text-xs text-gray-500">
                ({departmentBreakdown.total_departments} departments)
              </span>
            </div>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {departmentBreakdown.departments.map((dept, index) => (
              <div key={index} className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <h4 className="text-sm font-medium text-gray-800 truncate">{dept.department}</h4>
                  <span className="bg-purple-100 text-purple-800 text-xs px-2 py-1 rounded-full">
                    {dept.risk_count} risks
                  </span>
                </div>
                
                <div className="mb-3">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">Total Score</span>
                    <span className="font-medium text-gray-900">{dept.total_score.toFixed(2)}</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2 mt-1">
                    <div 
                      className="bg-purple-600 h-2 rounded-full" 
                      style={{ width: `${dept.percentage}%` }}
                    ></div>
                  </div>
                  <div className="text-xs text-gray-500 mt-1">{dept.percentage.toFixed(1)}% of total</div>
                </div>
                
                {dept.risks && dept.risks.length > 0 && (
                  <div className="space-y-1">
                    <h5 className="text-xs font-medium text-gray-700">Risks:</h5>
                    {dept.risks.slice(0, 6).map((risk, riskIndex) => (
                      <div key={riskIndex} className="flex items-center justify-between text-xs">
                        <span className="text-gray-600 truncate flex-1 mr-2">{risk.title}</span>
                        <span className="text-gray-900 font-medium">{risk.score.toFixed(1)}</span>
                      </div>
                    ))}
                    {dept.risks.length > 6 && (
                      <div className="text-xs text-gray-500">
                        +{dept.risks.length - 6} more risks
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {departmentBreakdown && (!departmentBreakdown.departments || departmentBreakdown.departments.length === 0) && (
        <div className="bg-white p-6 rounded-lg shadow-md mb-8">
          <div className="mb-4">
            <h3 className="text-lg font-semibold text-gray-800">Risk Score Breakdown by Department</h3>
            <p className="text-sm text-gray-600 mt-1">Data sourced from Risk Register using "Related Department" field</p>
            <div className="mt-2">
              <span className="text-sm text-gray-500">Total Aggregate Score: 0.0 (0 departments)</span>
            </div>
          </div>
          
          <div className="text-center py-8">
            <div className="text-4xl mb-2">📊</div>
            <p>No amount-based risks with departments found</p>
            <p className="text-sm">Add risks with amount impact units and assign departments to see breakdown</p>
          </div>
        </div>
      )}

      {/* Heat Map section has been removed */}
      <div className="bg-white p-6 rounded-lg shadow-md">
        <div className="text-center py-8">
          <div className="text-4xl mb-2">📊</div>
          <p className="text-lg font-semibold text-gray-800">Heat Map Functionality Removed</p>
          <p className="text-sm text-gray-600">Heat map visualization has been removed from the system</p>
        </div>
      </div>
      
    </main>
  );
};