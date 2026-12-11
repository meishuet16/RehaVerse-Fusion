import { Camera, EyeOff, Trash2, VideoOff, Watch, type LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';
import { Card, CardHeader, PageHeader, StatusLabel } from '../../shared/components';
import './SettingsPage.css';

interface SettingRowProps {
  icon: LucideIcon;
  title: string;
  description: ReactNode;
  status: ReactNode;
}

function SettingRow({ icon: Icon, title, description, status }: SettingRowProps) {
  return (
    <li className="rv-setting">
      <span className="rv-setting__icon" aria-hidden="true">
        <Icon />
      </span>
      <div className="rv-setting__text">
        <h3 className="rv-setting__title">{title}</h3>
        <p className="rv-setting__description">{description}</p>
      </div>
      <div className="rv-setting__status">{status}</div>
    </li>
  );
}

export default function SettingsPage() {
  return (
    <>
      <PageHeader
        eyebrow="Preferences"
        title="Settings"
        description="Privacy information, camera, data and device preferences."
      />

      <div className="rv-settings">
        <Card aria-labelledby="settings-privacy">
          <CardHeader
            titleId="settings-privacy"
            title="Privacy"
            description="How RehaVerse Fusion treats your movement data."
          />
          <ul className="rv-setting-list">
            <SettingRow
              icon={VideoOff}
              title="Video recording"
              description="RehaVerse Fusion does not save video. Comparisons use movement landmarks — points that mark joint positions."
              status={<StatusLabel tone="success">Never stored</StatusLabel>}
            />
            <SettingRow
              icon={EyeOff}
              title="Local processing"
              description="RehaVerse Fusion runs on your own computer. It does not send data to external analytics or cloud services."
              status={<StatusLabel tone="success">On</StatusLabel>}
            />
          </ul>
        </Card>

        <Card aria-labelledby="settings-camera">
          <CardHeader
            titleId="settings-camera"
            title="Camera"
            description="Choose which camera to use for recording."
          />
          <ul className="rv-setting-list">
            <SettingRow
              icon={Camera}
              title="Camera access"
              description="Camera choice will be available once recording is enabled. Access is only requested when you start a recording."
              status={<StatusLabel>Not available yet</StatusLabel>}
            />
          </ul>
        </Card>

        <Card aria-labelledby="settings-data">
          <CardHeader
            titleId="settings-data"
            title="Your data"
            description="Manage the sessions saved under your account."
          />
          <ul className="rv-setting-list">
            <SettingRow
              icon={Trash2}
              title="Delete my sessions"
              description="Ask for your saved sessions and their linked records to be deleted. This will be available once sessions can be saved."
              status={<StatusLabel>Not available yet</StatusLabel>}
            />
          </ul>
        </Card>

        <Card aria-labelledby="settings-devices">
          <CardHeader
            titleId="settings-devices"
            title="Devices"
            description="Optional devices that may add motion data to a session."
          />
          <ul className="rv-setting-list">
            <SettingRow
              icon={Watch}
              title="Apple Watch"
              description="Wearable support is an optional extension still being evaluated. RehaVerse Fusion works fully with a webcam alone."
              status={<StatusLabel>Not available</StatusLabel>}
            />
          </ul>
        </Card>
      </div>
    </>
  );
}
