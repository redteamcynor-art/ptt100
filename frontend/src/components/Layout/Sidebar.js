import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { cn } from '../../lib/utils';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import {
  BarChart3,
  CheckCircle,
  Home,
  Settings,
  Users,
  Activity,
  PlusCircle,
  TrendingUp
} from 'lucide-react';

const navigation = [
  {
    name: 'Dashboard',
    href: '/',
    icon: Home,
    current: false,
  },
  {
    name: 'Status Checks',
    href: '/status-checks',
    icon: CheckCircle,
    current: false,
  },
  {
    name: 'Analytics',
    href: '/analytics',
    icon: BarChart3,
    current: false,
  },
  {
    name: 'Clients',
    href: '/clients',
    icon: Users,
    current: false,
  },
  {
    name: 'Activity',
    href: '/activity',
    icon: Activity,
    current: false,
  },
];

const quickActions = [
  {
    name: 'Create Status Check',
    href: '/status-checks/create',
    icon: PlusCircle,
    color: 'bg-blue-600 hover:bg-blue-700',
  },
  {
    name: 'View Analytics',
    href: '/analytics',
    icon: TrendingUp,
    color: 'bg-green-600 hover:bg-green-700',
  },
];

const Sidebar = ({ isOpen, onClose }) => {
  const location = useLocation();

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <div 
          className="fixed inset-0 z-20 bg-black bg-opacity-50 lg:hidden"
          onClick={onClose}
        />
      )}

      {/* Sidebar */}
      <div className={cn(
        "fixed inset-y-0 left-0 z-30 w-64 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700 transform transition-transform duration-300 ease-in-out lg:translate-x-0 lg:static lg:inset-0",
        isOpen ? "translate-x-0" : "-translate-x-full"
      )}>
        <div className="flex flex-col h-full">
          {/* Navigation */}
          <nav className="flex-1 px-4 py-6 space-y-2">
            <div className="space-y-1">
              {navigation.map((item) => {
                const isActive = location.pathname === item.href;
                return (
                  <NavLink
                    key={item.name}
                    to={item.href}
                    onClick={onClose}
                    className={cn(
                      "group flex items-center px-3 py-2 text-sm font-medium rounded-lg transition-colors",
                      isActive
                        ? "bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-200"
                        : "text-gray-700 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-800"
                    )}
                  >
                    <item.icon className="mr-3 h-5 w-5 flex-shrink-0" />
                    {item.name}
                    {item.badge && (
                      <Badge className="ml-auto" variant="secondary">
                        {item.badge}
                      </Badge>
                    )}
                  </NavLink>
                );
              })}
            </div>

            {/* Quick Actions */}
            <div className="pt-6">
              <h3 className="px-3 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Quick Actions
              </h3>
              <div className="mt-3 space-y-2">
                {quickActions.map((action) => (
                  <NavLink
                    key={action.name}
                    to={action.href}
                    onClick={onClose}
                  >
                    <Button
                      className={cn(
                        "w-full justify-start text-white",
                        action.color
                      )}
                      size="sm"
                    >
                      <action.icon className="mr-2 h-4 w-4" />
                      {action.name}
                    </Button>
                  </NavLink>
                ))}
              </div>
            </div>
          </nav>

          {/* Footer */}
          <div className="p-4 border-t border-gray-200 dark:border-gray-700">
            <div className="flex items-center space-x-3">
              <div className="w-2 h-2 bg-green-400 rounded-full"></div>
              <span className="text-sm text-gray-600 dark:text-gray-400">
                System Operational
              </span>
            </div>
          </div>
        </div>
      </div>
    </>
  );
};

export default Sidebar;